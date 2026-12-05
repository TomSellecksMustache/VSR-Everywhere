# Screenshot comparisons

[Overview](../README.md) · [Documentation](README.md) · [Settings](configuration.md)

**Left: original with Lanczos upscaling. Middle: VSR upscaling. Right: VSR + Auto HDR.** All three panels use the same source frame, delivery size, and crop.

The images are **Ultra HDR JPEGs with gain maps**, containing both a standard-range base image and the captured HDR rendition. An HDR-capable browser and HDR display can reconstruct the HDR range. Other viewers show the SDR base, including a tone-mapped preview of the third panel. That fallback cannot reproduce HDR peak brightness. Enable HDR in the operating system and open the original image when checking an HDR viewer.

The two SDR panels keep the same 203-nit reference white in the HDR rendition. The third panel preserves the actual BT.2020/PQ output from NVIDIA TrueHDR, configured for 1000-nit highlights. A dark scene does not necessarily contain bright highlights. No manual brightness or saturation boost was added to suggest HDR.

Overviews contain three 1280 × 720 panels. Detail images contain three unresized 1280 × 960 crops from the 4K canvases. Open an image for full-size inspection; GitHub may shrink it on the page. These high-quality JPEGs are not lossless.

## Doctor Who — 720p live action

### Scene 1 · 14:59.45

![Doctor Who, scene 1 — Original upscaling, VSR upscaling, and VSR plus HDR](assets/comparisons/doctor-who-scene-1-overview-hdr.jpg)

[Inspect the detail crop](assets/comparisons/doctor-who-scene-1-detail-hdr.jpg). This scene includes clothing, hair, and a screen within the picture.

### Scene 2 · 29:58.90

![Doctor Who, scene 2 — Original upscaling, VSR upscaling, and VSR plus HDR, face and hair detail](assets/comparisons/doctor-who-scene-2-detail-hdr.jpg)

[View the whole frame](assets/comparisons/doctor-who-scene-2-overview-hdr.jpg). Compare eyelashes, hair, skin texture, and edges around the on-screen graphics. Strong enhancement can change the appearance of fine texture.

## Futurama — 720p animation

### Scene 1 · 07:32.08

![Futurama, scene 1 — Original upscaling, VSR upscaling, and VSR plus HDR, line art and background detail](assets/comparisons/futurama-scene-1-detail-hdr.jpg)

[View the whole frame](assets/comparisons/futurama-scene-1-overview-hdr.jpg).

### Scene 2 · 15:04.16

![Futurama, scene 2 — Original upscaling, VSR upscaling, and VSR plus HDR](assets/comparisons/futurama-scene-2-overview-hdr.jpg)

[Inspect the detail crop](assets/comparisons/futurama-scene-2-detail-hdr.jpg). Look at outlines, lettering, and ringing around high-contrast edges.

## The Venture Bros. — 480p animation

### Scene 1 · 07:35.25

![The Venture Bros., scene 1 — Original upscaling, VSR upscaling, and VSR plus HDR, character outline detail](assets/comparisons/venture-bros-scene-1-detail-hdr.jpg)

[View the whole frame](assets/comparisons/venture-bros-scene-1-overview-hdr.jpg).

### Scene 2 · 15:10.49

![The Venture Bros., scene 2 — Original upscaling, VSR upscaling, and VSR plus HDR](assets/comparisons/venture-bros-scene-2-overview-hdr.jpg)

[Inspect the detail crop](assets/comparisons/venture-bros-scene-2-detail-hdr.jpg). These panels show an object close-up with diagonal lines and small details.

## Xena — 480p live action

**The provided source was 10-bit SDR.** It was converted to an 8-bit SDR intermediate before either side was generated. These images do not demonstrate native 10-bit input support. The original video was unchanged.

### Scene 1 · 14:45.49

![Xena, scene 1 — Original upscaling, VSR upscaling, and VSR plus HDR, dark textures](assets/comparisons/xena-scene-1-overview-hdr.jpg)

[Inspect the detail crop](assets/comparisons/xena-scene-1-detail-hdr.jpg). Dark textures make source noise and compression artifacts visible.

### Scene 2 · 29:30.98

![Xena, scene 2 — Original upscaling, VSR upscaling, and VSR plus HDR, face detail](assets/comparisons/xena-scene-2-detail-hdr.jpg)

[View the whole frame](assets/comparisons/xena-scene-2-overview-hdr.jpg). Sharpening cannot reliably recover detail that is absent from a compressed source; judge noise and texture as well as edge definition.

## Capture profile

| Setting | Value |
| --- | --- |
| VSR quality | ULTRA |
| Strength | 1 |
| Processing canvas | 5120 × 2880 |
| Delivery canvas | 3840 × 2160 |
| Video | 60 Mbps HEVC Main for SDR; HEVC Main 10, BT.2020/PQ for HDR |
| NVENC preset / tune | p7 / hq |
| Lookahead / CQ | 12 / 1 |
| Spatial AQ / temporal AQ | On / off |
| Interpolation | Off, to compare exact source frames |
| Auto HDR | Third panel only; 1000-nit target |

This is a high-quality comparison profile, not the new-install default. Lookahead 12 selects the compatible FFmpeg encoder path. NVIDIA VSR enhancement still runs on the GPU, but this path transfers enhanced frames through system memory before encoding.

## How the comparisons were made

1. Two short intervals were selected from each user-provided video, at roughly one-third and two-thirds of its duration.
2. Lossless 8-bit intermediates kept frame selection consistent. Xena required the explicit bit-depth conversion described above.
3. Each sample supplied 48 frames to the production worker's rendering path, once for VSR and once for VSR + HDR. Frames 16 and 40 were selected from the input and both encoded results. Interpolation stayed off.
4. The original used Lanczos upscaling. Both enhanced panels came from the worker's actual HEVC output, using identical processing/delivery geometry. HDR video was checked for 10-bit BT.2020/PQ signaling before extraction.
5. HDR pixels were decoded with the ST.2084 transfer function into absolute luminance. SDR reference panels were converted to the same BT.2020 linear-light space at 203-nit white. Identical crops and linear-light overview resizing kept the three panels aligned.
6. Google's [libultrahdr](https://github.com/google/libultrahdr) 2.0.2 encoded the genuine HDR rendition and an sRGB fallback, with both ISO 21496-1 and XMP gain-map metadata. The fallback's HDR panel uses a Mobius tone map; the embedded HDR rendition retains the captured range.
7. Each JPEG was decoded back to linear HDR and compared numerically with its source pixels. Frame counts, dimensions, color metadata, and gain-map metadata were checked. No extra sharpening or AI image editing was applied to the stills.

[Capture profile, image hashes, and HDR reconstruction checks](assets/comparisons/capture-profile.json).

These captures show the profile above, with fixed matching framing, rather than startup or automatic cropping behavior. HDR appearance also depends on the viewer's color management, display capability, and tone mapping. An SDR screenshot of this page cannot preserve its HDR brightness.

These stills do not measure temporal artifacts, sustained throughput, or long-session A/V drift. Sample footage belongs to its respective rights holders.
