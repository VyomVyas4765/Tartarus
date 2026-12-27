---
title: Data Appended After EOF
slug: data-appended-after-eof
tags: [steganography, appended-data, zip, jpeg, png, forensics]
---

# Data Appended After EOF

## What is it?

basically appending data after eof is just adding extra bytes after the point where an image officially ends. since the hidden stuff sits outside the actual picture data, the image itself doesnt change at all and still looks normal when you open it in a regular viewer.

## How does it work?

image formats use end markers to show where the picture stops. a jpg ends with FF D9 and a png ends with its IEND chunk. many viewers just stop reading there and ignore whatever extra data comes after. zip tools read from the other end though, scanning near the end of the file for the end of central directory (eocd) record, 50 4B 05 06. because of that, one file can act as both a normal picture and a working zip at the same time.

```text
start of file                                                         end of file
+--------------------------------+----------------------------------------------+
| FF D8 ... image data ... FF D9 | 50 4B 03 04 ... flag.txt ... 50 4B 05 06 ... |
+--------------------------------+----------------------------------------------+
|--- image viewer reads this ----|---------------- appended ZIP ----------------|
  stops at the end marker            ZIP tool looks for 50 4B 05 06 from the end
```

## Example

for my #32 sample, my pen drawing jpg was 285,188 bytes. i put the flag in flag.txt, zipped it into a 139 byte file, and joined them together on windows using copy /b so the zip went right after the jpg. that brought the final file to 285,327 bytes, and it still opened fine as a drawing while unzipping gave back the flag.

## How to detect it?

to detect it you can check for extra bytes after the end marker or run binwalk, which found my zip right at byte 285,188. dont just trust seeing 50 4B though because those bytes can show up by chance in image data, so always test that the zip actually opens instead of guessing. strings can miss it too since zip compression hides plain text, which is why it missed my flag. also re-saving the image as a jpg or png strips the zip off completely, which happened when i tested both formats on my drawing.

## Which Tartarus tool finds it?

right now in tartarus, png_chunks catches this in pngs and flagged "156 trailing bytes after IEND" on another sample. no tartarus analyzer flags appended data in a jpg like mine today though. the readme does mention binwalk, which would catch it, but it isnt actually in the code yet so jpgs slip past it for now.

## Sources

- [HackTricks: image steganography](https://github.com/HackTricks-wiki/hacktricks/blob/master/src/stego/images/README.md)
- [PNG Specification (Third Edition), W3C](https://www.w3.org/TR/png-3/)
- [JPEG standard, ITU-T T.81](https://www.w3.org/Graphics/JPEG/itu-t81.pdf)
- [ZIP file format specification (APPNOTE), PKWARE](https://pkwaredownloads.blob.core.windows.net/pem/APPNOTE.txt)
- [binwalk](https://github.com/ReFirmLabs/binwalk)
