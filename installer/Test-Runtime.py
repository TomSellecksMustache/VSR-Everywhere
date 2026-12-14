"""Prove CUDA, VSR, HEVC, AAC, and HLS work using generated test media."""
from __future__ import annotations
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import tempfile


def verify_test_pixels(pixels):
    if pixels and len(pixels) % 3 == 0:
        ranges = (max(pixels[channel::3]) - min(pixels[channel::3]) for channel in range(3))
        if max(ranges) >= 8:
            return
    raise RuntimeError('VSR returned a blank or constant synthetic test image. Check NVIDIA VFX/driver compatibility. Jellyfin has not been changed.')


def verify_stream_format(streams, args):
    video = next(s for s in streams if s['codec_type'] == 'video')
    audio = next(s for s in streams if s['codec_type'] == 'audio')
    if (video['codec_name'] != 'hevc' or video['width'] != args.stream_width
            or video['height'] != args.stream_height or audio['codec_name'] != 'aac'):
        raise RuntimeError('The encoded test stream did not match the requested format.')
    if args.auto_hdr and (video.get('profile') != 'Main 10'
            or video.get('pix_fmt') != 'yuv420p10le' or video.get('color_transfer') != 'smpte2084'
            or video.get('color_primaries') != 'bt2020' or video.get('color_space') != 'bt2020nc'):
        raise RuntimeError('The HDR test stream was not 10-bit HEVC Main 10 BT.2020/PQ.')
    if Fraction(video['r_frame_rate']) != 24:
        raise RuntimeError('The test output did not retain the 24 fps source rate.')
    return video


def verify_interpolation(args):
    """Force one generated frame: a short adaptive encode may never sample anchors."""
    import av
    import numpy as np
    import torch
    from nvvfx import VideoSuperRes
    from vsr_enhancements import Enhancements, unpack_hdr
    from vsr_everywhere import geometry
    from vsr_metrics import StageMetrics

    rng = np.random.default_rng(7)
    pixels = rng.integers(20, 80, (1080, 1920, 3), dtype=np.uint8)
    pixels[300:750, 500:950] = [170, 130, 90]
    left = av.VideoFrame.from_ndarray(pixels, format='rgb24')
    right = av.VideoFrame.from_ndarray(np.roll(pixels, 40, axis=1), format='rgb24')
    effect = state = None
    try:
        if not args.no_vsr:
            size = geometry(1920, 1080, 1, 1, args.processing_width, args.processing_height)
            effect = VideoSuperRes(quality=VideoSuperRes.QualityLevel[args.quality], strength=.75,
                                  device=0, image_encoding=VideoSuperRes.ImageEncoding.RGB8)
            effect.input_width, effect.input_height = 1920, 1080
            effect.output_width, effect.output_height = size.vsr_width, size.vsr_height
            effect.load()
        state = Enhancements(args, 24)
        stats = StageMetrics()
        previous = state.render(left, 0, effect, Fraction(1), 0, stats)
        current = state.render(right, 2, effect, Fraction(1), 0, stats)
        middle = state.frame((left, right, Fraction(1, 2), 1, 0, 2), 24, effect, Fraction(1), 0, stats)
        stats.resolve()
        if args.auto_hdr:
            previous, current = unpack_hdr(previous), unpack_hdr(current)
        if (state.generated != 1 or tuple(middle.shape) != (3, args.stream_height, args.stream_width)
                or not torch.isfinite(middle).all().item()
                or (middle - previous).abs().mean().item() <= .00001
                or (middle - current).abs().mean().item() <= .00001):
            raise RuntimeError('Interpolation failed to generate a moving intermediate frame with the configured VSR/HDR effects.')
        return state.generated
    finally:
        if state is not None:
            state.close()
        if effect is not None:
            effect.close()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--worker", required=True)
    p.add_argument("--ffmpeg", required=True)
    p.add_argument("--ffprobe", required=True)
    p.add_argument("--processing-width", default=3840, type=int)
    p.add_argument("--processing-height", default=2160, type=int)
    p.add_argument("--stream-width", default=3840, type=int)
    p.add_argument("--stream-height", default=2160, type=int)
    p.add_argument("--quality", default="STREAMING_MEDIUM")
    p.add_argument("--nvenc-lookahead", type=int, default=0)
    p.add_argument("--no-vsr", action='store_true')
    p.add_argument("--auto-hdr", action='store_true')
    p.add_argument("--frame-interpolation", action='store_true')
    p.add_argument("--report", required=True)
    args = p.parse_args()
    sys.path.insert(0, str(Path(args.worker).resolve().parent))
    import torch
    import av
    import numpy
    from nvvfx import VideoSuperRes
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable. Install a compatible NVIDIA driver and run setup again.")
    from vsr_enhancements import validate_hardware
    validate_hardware(args, torch.cuda)
    gpu = torch.cuda.get_device_name(0)
    print(f"Checking video processing on {gpu}...", flush=True)
    interpolated = verify_interpolation(args) if args.frame_interpolation else 0
    # Synthetic media only: no library files, user credentials, or server changes.
    with tempfile.TemporaryDirectory(prefix="VsrEverywhere-Check-") as temp:
        root = Path(temp)
        source = root / "source.mp4"
        output = root / "hls" / "index.m3u8"
        subprocess.run([args.ffmpeg, "-hide_banner", "-nostdin", "-loglevel", "error", "-y",
                        "-f", "lavfi", "-i", "testsrc2=size=1920x1080:rate=24",
                        "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                        "-t", "0.125", "-c:v", "mpeg4", "-q:v", "5", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-shortest", str(source)], check=True, timeout=60)
        cmd = [sys.executable, args.worker, str(source), "--output", str(output),
               "--hls", "--seconds", "0.125", "--ffmpeg", args.ffmpeg, "--ffprobe", args.ffprobe,
               "--segment-type", "mpegts", "--quality", args.quality,
               "--nvenc-lookahead", str(args.nvenc_lookahead),
               "--processing-width", str(args.processing_width),
               "--processing-height", str(args.processing_height),
               "--stream-width", str(args.stream_width), "--stream-height", str(args.stream_height)]
        if args.frame_interpolation:
            cmd += ['--frame-interpolation']
        if args.no_vsr:
            cmd += ['--no-vsr']
        if args.auto_hdr:
            cmd += ['--auto-hdr']
        result = subprocess.run(cmd, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=300)
        print(result.stdout, flush=True)
        if result.returncode:
            log = output.parent / "ffmpeg-vsr.log"
            if log.exists():
                print(log.read_text(encoding="utf-8", errors="replace")[-8000:], flush=True)
            raise RuntimeError("VSR/HEVC playback test failed. Jellyfin has not been changed.")
        result = subprocess.run([args.ffprobe, "-v", "error", "-show_streams", "-of", "json", str(output)],
                                text=True, capture_output=True, check=True, timeout=60)
        streams = json.loads(result.stdout)["streams"]
        video = verify_stream_format(streams, args)
        with av.open(str(output)) as encoded:
            frame = next(encoded.decode(video=0))
            verify_test_pixels(frame.reformat(width=64, height=36, format='rgb24').to_ndarray().tobytes())
        report = {"success": True, "gpu": gpu, "torch": torch.__version__, "python": sys.version,
                  "processing": [args.processing_width, args.processing_height],
                  "stream": [video["width"], video["height"]], "videoCodec": "hevc", "audioCodec": "aac",
                  "nvencLookahead": args.nvenc_lookahead,
                  "autoHdr": args.auto_hdr, "frameInterpolation": args.frame_interpolation,
                  "interpolatedFramesVerified": interpolated,
                  "sourceFps": '24/1', "outputFps": video['r_frame_rate']}
        Path(args.report).write_text(json.dumps(report, indent=2), encoding="utf-8")
        print("VSR, HEVC, AAC, and HLS checks passed.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Setup check failed: {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
