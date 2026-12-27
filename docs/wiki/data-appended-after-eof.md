---
title: Data Appended After EOF
slug: data-appended-after-eof
tags: [steganography, appended-data, zip, jpeg, png, forensics]
---

# Data Appended After EOF

## What is it?

Basically, appending data after EOF is just adding extra bytes after the point where an image officially ends. Since the hidden stuff sits outside the actual picture data, the image itself doesn't change at all and still looks normal when you open it in a regular viewer.

## How does it work?

Image formats use end markers to show where the picture stops. A JPEG ends with `FF D9` and a PNG ends with its `IEND` chunk. Many viewers just stop reading there and ignore whatever extra data comes after. ZIP tools read from the other end though, scanning near the end of the file for the End of Central Directory (EOCD) record, `50 4B 05 06`. Because of that, one file can act as both a normal picture and a working ZIP at the same time.

```text
start of file                                                         end of file
+--------------------------------+----------------------------------------------+
| FF D8 ... image data ... FF D9 | 50 4B 03 04 ... flag.txt ... 50 4B 05 06 ... |
+--------------------------------+----------------------------------------------+
|--- image viewer reads this ----|---------------- appended ZIP ----------------|
  stops at the end marker            ZIP tool looks for 50 4B 05 06 from the end
```

## Example

For my #32 sample, my pen drawing JPEG was 285,188 bytes. I put the flag in `flag.txt`, zipped it into a 139 byte file, and joined them together on Windows using `copy /b` so the ZIP went right after the JPEG. That brought the final file to 285,327 bytes, and it still opened fine as a drawing while unzipping gave back the flag.

## How to detect it?

To detect it, you can check for extra bytes after the end marker or run `binwalk`, which found my ZIP right at byte 285,188. Don't just trust seeing `50 4B` though, because those bytes can show up by chance in image data, so always test that the ZIP actually opens instead of guessing. `strings` can miss it too since ZIP compression hides plain text, which is why it missed my flag.

Re-saving the image can also remove the ZIP, but it depends on the tool. When I re-saved my drawing as a JPEG and as a PNG with `System.Drawing` in PowerShell, neither new file opened as a ZIP anymore. Another tool or workflow could keep the extra bytes.

## Which Tartarus tool finds it?

Right now in Tartarus, `png_chunks` catches this in PNGs and flagged "156 trailing bytes after IEND" on another sample. No Tartarus analyzer flags appended data in a JPEG like mine today though. The README does mention `binwalk`, which would catch it, but it isn't actually in the code yet, so JPEGs slip past it for now.

## Sources

- [HackTricks: image steganography](https://github.com/HackTricks-wiki/hacktricks/blob/master/src/stego/images/README.md)
- [PNG Specification (Third Edition), W3C](https://www.w3.org/TR/png-3/)
- [JPEG standard, ITU-T T.81](https://www.w3.org/Graphics/JPEG/itu-t81.pdf)
- [ZIP file format specification (APPNOTE), PKWARE](https://pkwaredownloads.blob.core.windows.net/pem/APPNOTE.txt)
- [binwalk](https://github.com/ReFirmLabs/binwalk)
