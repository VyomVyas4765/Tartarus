---
title: Colour-Palette Tricks in Steganography
slug: colour-palette-tricks
tags: [steganography, palette, png, gif, forensics]
---

# Colour-Palette Tricks

## What is it?

Indexed image formats such as GIF and indexed PNG do not store full red, green, and blue values inside every pixel. Instead, they store a colour lookup table (the `PLTE` chunk in PNG) with up to 256 colours, and each pixel holds a 1, 2, 4, or 8-bit index pointing to one slot in that palette. (Note: an 8-bit PNG can also be grayscale or truecolor rather than indexed.)

Colour-palette steganography hides secret data inside the palette order, unused palette slots, or very close colour shades without changing how the picture looks to the human eye.

## How does it work?

There are three common tricks used in CTF challenges:

1. **Duplicate or near-identical colours:** Two slots in the palette look almost identical (for example `#12403A` and `#12403B`). Selecting slot A vs slot B per pixel encodes a `0` or `1` bit while the image looks unchanged.
2. **Reordering palette indices:** Sorting or permuting palette entries encodes bits in the index mapping (`EzStego` uses a sorted palette so LSB flips stay visually smooth).
3. **Hidden data in unused palette slots:** Using 60 colours does not guarantee 256 palette entries, since the `PLTE` chunk can be shorter. However, if a palette contains extra slots that no pixel references, secret ASCII or hex bytes can sit inside those unused entries, so you should inspect both the actual `PLTE` chunk length and the pixel-referenced indices (`img.histogram()`).

```text
Normal Indexed Image:
  Palette [0: #000000, 1: #102030, ... 255: #FFFFFF]
  Pixel (x, y) ---> Index 1 ---> Shows #102030

Palette Trick (Near-Duplicate Slots):
  Palette [1: #102030 (bit 0), 2: #102031 (bit 1)]
  Pixel (x, y) ---> Index 1 or 2 ---> Looks identical, leaks 1 bit
```

## Example

Suppose an indexed PNG has a dark green sky using `#12403A` at palette slot 1, and the creator adds a nearly identical shade, `#12403B`, at slot 2. Visually, both look the same, so slot 1 can represent `0` and slot 2 can represent `1`. To hide the letter `A` (`01000001`), eight sky pixels are assigned to `[1, 2, 1, 1, 1, 1, 1, 2]`. Checking `img.getpalette()` reveals both near-identical colours. Remapping the two slots to contrasting colours makes the hidden pixel pattern visible. The extracted bits must then be decoded from binary into text to recover the letter `A`.

## How to detect it?

- Check the image colour mode and extract the raw `PLTE` / palette list using Python Pillow (`img.mode == "P"` and `img.getpalette()`).
- Look for repeated RGB triplets, RGB pairs differing by 1, or leftover entries never referenced by any pixel (`img.histogram()`).
- Randomize or remap palette slots to bright contrasting colours (for example alternating black, red, and neon green) in a script or tool like Stegsolve. Remapping makes hidden spatial patterns or concealed regions stand out visually, though bits encoded sequentially across pixel indices still need to be extracted and decoded before reading the text.

## Proposed Tartarus integration

Tartarus does not run palette checks yet (`backend/app/analyzers/` is currently an empty placeholder). As a proposed analyzer, palette inspection could work alongside the planned PNG chunk inspector: the chunk inspector would parse `PLTE` chunks and report their exact entry length, while the palette check flags unreferenced slots, near-duplicate RGB entries, and odd index planes.

## Sources

- [HackTricks' image steganography guide](https://github.com/HackTricks-wiki/hacktricks/blob/master/src/stego/images/README.md)
- [W3C PNG Specification - PLTE Palette Chunk](https://www.w3.org/TR/PNG/#11PLTE)
- [Pillow Documentation - Image Modes and Palettes](https://pillow.readthedocs.io/en/stable/handbook/concepts.html#modes)
