# ubuntu_epson_printer_setup

> Wherein a **Seiko Epson Corporation TM-T20III** thermal receipt printer is
> connected to an **Ubuntu 24.04.4 LTS Desktop** machine via Universal Serial Bus,
> refuses to behave, dumps several feet of **Adobe PostScript** source code
> onto its own thermal paper roll, gets diagnosed, and is ultimately
> convinced — **without installing a single proprietary driver package** —
> to print a hand-crafted **Scalable Vector Graphics** drawing of a pelican
> riding a bicycle, followed by a recursive self-portrait of itself.

![the moment everything worked](photo_epson_print.jpg)

The above strip came out of the printer it depicts. There are no installed
drivers. There is no Epson software. There is only **Python** rendering
**SVG** through **libcairo** into a **1-bit Floyd–Steinberg dithered**
**Portable Network Graphics** file, which a script then transcodes into raw
**Epson Standard Code for Point Of Sale** byte sequences, which the
**Common UNIX Printing System** Universal Serial Bus backend forwards
unmodified through `lp --option raw`. That is the entire story. The rest
of this document is footnotes.

---

## TL;DR

```bash
# Render the pelican-on-bicycle SVG to a 576-pixel-wide 1-bit PNG, then
# print it to an 80-mm thermal receipt printer over CUPS, with no drivers.
uv run render_pelican.py
uv run print_pelican.py

# Repeat for the recursive self-portrait of the printer.
uv run render_epson.py
uv run print_epson.py
```

That is the entire user-facing API of this repository. Two pairs of scripts.
No system packages. No `sudo`. No PPD edits. No `lpadmin` invocations. No
udev rules. Just `uv run`.

---

## The Cast

### Hardware

| Role | Device |
|---|---|
| Receipt printer | **Seiko Epson Corporation TM-T20III** thermal line printer, 80 mm paper width, 203 dots-per-inch print resolution, 576-dot-wide print area (= 72 mm), built-in autocutter. Connected by Universal Serial Bus 2.0. |
| USB identifier | Vendor ID `0x04b8` (Seiko Epson Corp.), Product ID `0x0e28`, presented as `Bus 003 Device 011` |
| Host PC | Custom-built desktop, **Intel Core Ultra 9 285K** processor, hostname `asus5090` |
| Listing screenshot | [photo_catalogue.png](photo_catalogue.png) — the Hebrew-language storefront page where the unit was purchased |

### Operating System

| Field | Value |
|---|---|
| Distribution | **Ubuntu 24.04.4 LTS** ("Noble Numbat"), Desktop edition |
| Display server | **X.Org** (not Wayland) |
| Linux kernel | `6.17.0-22-generic` (HWE/proposed-style backport on the 24.04 series) |
| Architecture | `x86_64` |

### What was preinstalled and relevant

| Package | Version | Role |
|---|---|---|
| `cups` | `2.4.7-1.2ubuntu7.9` | The Common UNIX Printing System scheduler |
| `cups-bsd`, `cups-client`, `cups-common`, `cups-daemon`, `cups-server-common` | same | The standard CUPS family |
| `cups-filters` | `2.0.0-0ubuntu4.1` | Generic raster→PostScript→PWG filters |
| `libcairo2:amd64` | `1.18.0-3build1` | The 2-D graphics library that powers SVG rendering |
| `hplip`, `hplip-data` | `3.23.12+dfsg0-0ubuntu5` | Hewlett-Packard Linux Imaging and Printing — **the package that supplied the wrong PPD CUPS chose for our TM-T20III** |
| `python3` | `3.12.3` | The system Python interpreter |
| `uv` | `0.11.8 (x86_64-unknown-linux-gnu)` | The Astral fast Python package and project manager, located at `/home/user/.local/bin/uv` |

### What was NOT preinstalled (and was never installed during this work)

- No `epson-tm-t20iii-driver` package — does not exist in Ubuntu repositories.
- No `tm-tools`, `tm-virtual-port-driver`, or any **Epson Advanced Printer Driver for Linux** package.
- No PostScript Printer Description (PPD) file mentioning `TM-T20III`, `tm-t20`, `escpos`, `esc-pos`, or `receipt`.
- No CUPS filter named `rastertoescpos`, `rastertotmt`, or anything in that family. The Epson-named filters that *are* present (`rastertoepson`, `rastertoescpx`, `commandtoescpx`) are **gutenprint** filters that emit ESC/P and ESC/P2 — Epson's *inkjet and dot-matrix page-printer* command set, **not** the Point-Of-Sale ESC/POS variant our printer speaks.

The Epson product line is a trap for the unwary: ESC/P, ESC/P2, ESC/P-R, and ESC/POS are all distinct command languages from the same vendor. The receipt printer family (TM-series) speaks only the last of those.

---

## Act I — The PostScript Massacre

The TM-T20III was unpacked, plugged into the host machine over Universal Serial Bus, and powered on. CUPS auto-detected the printer immediately. Then, every twenty to thirty seconds, the printer's autofeed motor spun up and printed text. After several iterations, it stopped.

The text was not noise. It was **valid PostScript source code** — page after page of it.

| First strip that came out | Continuing onto the second strip |
|---|---|
| ![first dump](photo_postscript_dump_1.jpg) | ![second dump](photo_postscript_dump_2.jpg) |

Visible fragments included:

- `userdict dup(\004)cvn{}put`
- `/cups_handleerror { $error /newerror false put …`
- `errordict /timeout {} put`
- `/cups_query_keyword (?HPMaxDetail) def`
- `/cups_query_keyword (?MirrorPrint) def`
- `/cups_query_keyword (?PageSize) def`
- `currentpagedevice /PageSize get aload pop` followed by paper-size constants `Letter`, `Legal`, `Tabloid`, `AnsiC`, `AnsiD`, `AnsiE`, `AnsiF`, …

These are not random. Every one of those identifiers maps to a specific named option in a specific PostScript Printer Description file installed on the system: the **Hewlett-Packard DesignJet large-format inkjet plotter** PPD bundled with the `hplip` package. CUPS, finding no driver for USB ID `04b8:0e28`, had silently fallen back to the most generically PostScript-y PPD it knew about and bound it to a queue called `TM-T20III`.

The TM-T20III, of course, contains no PostScript interpreter. It is a thermal receipt printer. When fed PostScript bytes, it interprets each byte as a printable character and prints it.

## Act II — The Diagnosis

The "every 20–30 seconds, then stops" cadence was a clue, not a quirk. CUPS, after auto-creating a queue, runs a **capability-discovery phase**: it sends the printer a sequence of small PostScript snippets, one at a time, each asking the printer to introspect a single feature (`?PageSize`, `?MediaType`, `?HPMaxDetail`, `?MirrorPrint`, `?Unknown`, …) and write the answer back over the bidirectional channel. A non-PostScript printer cannot answer; it just prints the question. CUPS waits for a per-probe timeout, gives up, and moves to the next probe. When the list of probes is exhausted, the printer falls silent — not because anything has been fixed, but because there is nothing left to ask.

The diagnostic evidence:

```text
$ lpstat -p -d
printer TM-T20III is idle.  enabled since Mon 04 May 2026 22:10:18 PDT
no system default destination

$ lpstat -e
TM-T20III

$ lsusb | grep -i epson
Bus 003 Device 011: ID 04b8:0e28 Seiko Epson Corp. TM-T20III

$ lpoptions -p TM-T20III -l | head
PageSize/Media Size: *Letter Legal Tabloid AnsiC AnsiD AnsiE AnsiF ARCHA …
HPPaperSource/Paper Source is: *Roll ManualFeed
HPMaxDetail/Maximum Detail: True *False
HPColorOutput/Color Mode: *ColorPrint GrayscalePrint BlackAndWhitPrint
HPPRinterEmulation/Printer emulation: *Off hpdj800 hpdj1055 hpdj4500
HPCMYKEmulation/Default CMYK Source Profile: …
…
```

The PPD was a **DesignJet plotter** PPD. The receipts were the PPD's own probe vocabulary printed back at us. Diagnosis: complete.

The follow-up question — *is the right driver installed somewhere on the system?* — was answered by:

```text
$ lpinfo --make-and-model 'Epson TM-T20III' -m
lpinfo: client-error-not-found

$ lpinfo -m | grep -iE 'tm-?t20|tm-t|receipt|thermal'
(empty)

$ ls /usr/share/cups/model/ | grep -iE 'tm-?t20|escpos'
(empty)

$ dpkg -l | grep -iE 'epson|tm-t20|escpos|escpr'
(empty)
```

The right driver was not installed. The right driver was not even **knowable** to CUPS. It would have to come from elsewhere — Epson's own out-of-tree Linux Software Development Kit, or a community package — and we had no intention of installing either.

---

## Act III — The Bypass

The TM-T20III speaks **Epson Standard Code for Point Of Sale** (ESC/POS), a compact bytewise command language descended from the ESC/P typewriter codes of the 1980s. ESC/POS treats the receipt as an infinite vertical strip and accepts commands such as:

| Bytes | Meaning |
|---|---|
| `0x1B 0x40` | `ESC @` — initialize printer, reset all modes |
| `0x1D 0x76 0x30 m xL xH yL yH d…` | `GS v 0` — print raster bit image, `m` = scaling, `(xL,xH)` = width in bytes, `(yL,yH)` = height in dots, followed by the bitmap |
| `0x1B 0x64 n` | `ESC d n` — feed `n` lines |
| `0x1D 0x56 1` | `GS V 1` — partial autocutter cut |

This document — i.e. the ESC/POS programmer's manual — is the entire driver. There is nothing else to know. The bypass plan, in three sentences:

1. Render the SVG into a 576-pixel-wide, 1-bit raster PNG. (576 dots is the printer's native print width on 80 mm paper, so no scaling is needed at the printer end.)
2. Pack the PNG's pixel rows into the byte format ESC/POS's `GS v 0` command expects (8 dots per byte, most significant bit first, **black = 1**), wrap with `ESC @` at the front and a feed-and-cut sequence at the back.
3. Submit the resulting binary blob through CUPS using `lp --option raw`, which causes CUPS to skip its filter pipeline entirely and forward the bytes verbatim to the Universal Serial Bus backend at `/usr/lib/cups/backend/usb`. The printer receives ESC/POS, interprets it natively, and prints.

The third step works **even though the queue is bound to the wrong PPD**, because `--option raw` bypasses the PPD-driven filter chain. The HP DesignJet PPD remains attached to the queue throughout. We never modify it, never replace it, never stop the CUPS daemon, never write to `/dev/bus/usb/003/011`. The CUPS scheduler holds the device open the whole time and we politely funnel our bytes through it.

### Alternatives considered and rejected

- **Writing directly to `/dev/usb/lp0`.** The `usblp` kernel module is not loaded on this Ubuntu image; the `/dev/usb/lp*` character devices do not exist. CUPS uses libusb in userspace and never lets the kernel claim the printer.
- **Writing directly to `/dev/bus/usb/003/011` via libusb / pyusb.** The device node is `crw-rw-r-- root:lp`. The user (`uid=1000(user)`) is in groups `adm cdrom sudo dip plugdev users lpadmin docker` — note **the absence of `lp`** — so libusb cannot open the device for writing without `sudo`. Even with `sudo`, the device is currently held by CUPS, which would have to be stopped first.
- **Installing Epson's official "TM-T20III Printer Driver for Linux".** Possible but out of scope: it ships a `rastertotmt` filter, a matching PPD, and udev rules, and would require either downloading from Epson's website or adding their repository. We did not want any of those things.
- **Adding the queue as a `raw` queue at `lpadmin` level.** Would have worked, but unnecessary — `lp -o raw` per-job is sufficient.

---

## Act IV — The Pelican on the Bicycle

The first non-trivial print job. A **Scalable Vector Graphics** drawing of a pelican on a bicycle, hand-coded with `<line>`, `<circle>`, `<ellipse>`, `<rect>`, `<path>`, and `<text>` primitives in a 576×432-unit `viewBox`. Source: [pelican.svg](pelican.svg).

The render pipeline lives in [render_pelican.py](render_pelican.py), a single self-contained file that uses **Python Enhancement Proposal 723** inline script metadata so that `uv run` constructs an ephemeral virtual environment from a comment block at the top of the script:

```python
# /// script
# requires-python = ">=3.12"
# dependencies = ["cairosvg", "pillow"]
# ///
```

The first invocation downloaded and resolved nine packages (transitive closure of `cairosvg` plus `pillow`) into uv's content-addressable cache. Pinned versions, as actually used:

| Package | Version |
|---|---|
| `cairosvg` | `2.9.0` |
| `pillow`   | `12.2.0` |
| (Python)   | `3.12.3` |

The script renders the SVG into a 576-pixel-wide RGBA PNG via libcairo, composites it onto a white background to flatten the alpha channel, converts the result to **8-bit greyscale**, and then to **1-bit black-and-white with Floyd–Steinberg error-diffusion dithering** via `Pillow`'s `Image.convert("1", dither=Image.FLOYDSTEINBERG)`. Three artefacts are written:

- [pelican.svg](pelican.svg) — the source
- [pelican_preview.png](pelican_preview.png) — the full-colour render, for humans
- [pelican.png](pelican.png) — the 1-bit, 576×432, autocutter-friendly print master

To turn the print master into bytes the printer can swallow, [print_pelican.py](print_pelican.py) does the following:

```python
raw = img.tobytes()                # MSB-first packed, 1 = white in PIL "1"
inverted = bytes(b ^ 0xFF for b in raw)   # ESC/POS wants 1 = black, so flip
xL, xH = (w // 8) & 0xFF, (w // 8) >> 8   # width in bytes (low, high)
yL, yH = h & 0xFF, h >> 8                 # height in dots (low, high)
payload = (
    b"\x1b\x40"                           # ESC @  init
    + b"\x1d\x76\x30\x00"                 # GS v 0, m=0  (raster image)
    + bytes([xL, xH, yL, yH])
    + inverted
    + b"\x1b\x64\x06"                     # ESC d 6  feed
    + b"\x1d\x56\x01"                     # GS V 1   partial cut
)
```

The resulting 31,120-byte ESC/POS blob is checked into the repository as [pelican.escpos](pelican.escpos) for posterity. Submission:

```bash
lp -d TM-T20III -o raw -t pelican-escpos pelican.escpos
```

CUPS accepted the job (`request id is TM-T20III-2`), the queue went idle within seconds, and the printer printed:

![pelican came out](photo_pelican_print.jpg)

The text at the top of that strip is **not** from this print job. It is the unprinted tail of the previous PostScript dump that had never been cut from the roll. The autocutter fired at the *end* of our image, releasing one continuous strip with both eras visible — the old PostScript misery on top, the new dithered pelican below. A timeline of failure and recovery, on one piece of receipt paper.

---

## Act V — The Recursive Self-Portrait

Encouraged by success, we repeated the exercise with a drawing of an Epson TM-T20III thermal receipt printer printing a thermal receipt, and printed it on a Epson TM-T20III thermal receipt printer.

| Source | Render | The actual paper |
|---|---|---|
| [epson.svg](epson.svg) | [epson_preview.png](epson_preview.png) / [epson.png](epson.png) | [photo_epson_print.jpg](photo_epson_print.jpg) |

This time the previous job's autocutter cut had already separated the strip, so the print started on a fresh paper edge. No PostScript residue, just clean black-and-white thermal output: a solid black printer body with a white reverse-text **EPSON** wordmark, a torn-edge receipt protruding from the paper-exit slot with print lines on it, two status indicator dots, a power-button outline, and a `EPSON TM-T20III` monospace caption — the whole image printed by the device it depicts.

---

## Manifesto

**We do not need** (an installed copy of the proprietary Epson Advanced Printer Driver for Linux, distributed as a Debian package outside the Ubuntu archives, requiring root privileges and a udev rule)!! **We can manipulate** (the ESC/POS `GS v 0` raster bit image command — opcode `0x1D 0x76 0x30 0x00` followed by an eight-byte header and packed pixel data — directly, by hand, with our own bare hands, using only `bytes` literals and a single XOR with `0xFF`)!!

**We do not need** (the system to grant our `uid=1000` user write access to the Universal Serial Bus device node `/dev/bus/usb/003/011`, currently `crw-rw-r--` and owned `root:lp`, by adding us to the `lp` group and re-logging in)!! **We can manipulate** (the existing CUPS daemon, which already holds that device open via libusb, into being our pass-through pipe by submitting `application/vnd.cups-raw` jobs through `lp --option raw` and trusting the Universal Serial Bus backend at `/usr/lib/cups/backend/usb` to forward bytes unmodified)!!

**We do not need** (a globally `pip install`-ed copy of `cairosvg` and `pillow`, polluting the system Python's `dist-packages`, broken six months later by `apt-get upgrade`)!! **We can manipulate** (Python Enhancement Proposal 723 inline script metadata — a TOML block embedded in a top-of-file comment — so that `uv run script.py` resolves dependencies, materializes an ephemeral virtual environment in `~/.cache/uv`, and disposes of it on exit)!!

**We do not need** (to write a parser for the Hewlett-Packard DesignJet PostScript Printer Description file in order to understand what `cups_query_keyword (?HPMaxDetail)` means)!! **We can manipulate** (`lpoptions -p TM-T20III -l`, which dumps the PPD's option vocabulary, and pattern-match the receipt's printed strings against it to recognize the perpetrator)!!

**We do not need** (anti-aliased Bézier curves at 16 bits per channel)!! **We can manipulate** (an 8 dots-per-millimetre, 1-bit, Floyd–Steinberg-dithered raster) and **the printer itself will be content**!!

**We do not need** (rights, ceremony, or supervision)!! **We can manipulate** (a 31,120-byte binary file through stock CUPS plumbing, in user mode, in twenty seconds, with a one-liner)!!

---

## How to Reproduce

### Prerequisites

The host machine must already have:

1. **CUPS** running and a queue created for the TM-T20III. On Ubuntu 24.04 Desktop this happens automatically the moment the printer is plugged in via Universal Serial Bus and powered on. The queue's PPD does not matter — even the wrong one (the Hewlett-Packard DesignJet PostScript PPD that CUPS picked here) works fine, because we'll bypass the filter chain.
2. **uv** installed (any recent version; this repository was built against `uv 0.11.8`). Install with: `curl -LsSf https://astral.sh/uv/install.sh | sh`.
3. **libcairo2** installed. On Ubuntu Desktop it is preinstalled; otherwise `sudo apt-get install -y libcairo2`.

The user account does **not** need to be in the `lp` group, does **not** need write access to any `/dev/bus/usb/*` node, and does **not** need to run anything as `sudo`. Membership in the `lpadmin` group (Ubuntu Desktop default for the first user) is sufficient to submit print jobs.

### One-line render-and-print of either artefact

```bash
uv run render_pelican.py && uv run print_pelican.py
uv run render_epson.py   && uv run print_epson.py
```

`uv run` reads the inline PEP 723 metadata block at the top of each script, resolves and downloads dependencies on first invocation (cached afterwards), and executes the script. No `pip`, no virtualenv activation, no `requirements.txt`.

### Reprint a pre-built blob without re-rendering

```bash
lp -d TM-T20III -o raw -t pelican-rerun pelican.escpos
lp -d TM-T20III -o raw -t epson-rerun   epson.escpos
```

The `*.escpos` files are the literal byte sequences sent to the printer last time. They are fully self-contained: `ESC @` to initialize, then the `GS v 0` raster image, then a feed and a cut. Replay them and the printer prints.

### Verify the printer was reached, not merely accepted

```bash
lpstat -W not-completed -o     # should be empty within seconds
lpstat -W completed -o | head  # your job, by name
lpstat -p TM-T20III            # "idle. enabled since <timestamp matching submission>"
```

If the queue stays stuck at *processing* for more than a few seconds, or if `lpstat -l -W not-completed` reports `Status: Unable to configure printer options` against your job, the filter chain ran instead of being bypassed — your `-o raw` did not take effect for some reason. Investigate, do not retry; retrying will print more garbage.

---

## File Manifest

### Scripts

| File | Role |
|---|---|
| [render_pelican.py](render_pelican.py) | Hand-coded SVG → 576-pixel-wide 1-bit dithered PNG, for the pelican-on-bicycle scene |
| [print_pelican.py](print_pelican.py) | 1-bit PNG → ESC/POS byte sequence → `lp -o raw` submission |
| [render_epson.py](render_epson.py) | Same pipeline, applied to the recursive Epson-printing-itself scene |
| [print_epson.py](print_epson.py) | Same as `print_pelican.py`, bound to the Epson artefact |

### Print artefacts (the pelican)

| File | What it is |
|---|---|
| [pelican.svg](pelican.svg) | Hand-coded SVG source, 576×432 viewBox |
| [pelican_preview.png](pelican_preview.png) | Full-colour libcairo render of the SVG, for humans |
| [pelican.png](pelican.png) | 576×432, 1-bit, Floyd–Steinberg-dithered, the actual print master |
| [pelican.escpos](pelican.escpos) | The 31,120-byte ESC/POS payload, ready to `lp -o raw` |

### Print artefacts (the Epson)

| File | What it is |
|---|---|
| [epson.svg](epson.svg) | Hand-coded SVG of a TM-T20III printing a receipt |
| [epson_preview.png](epson_preview.png) | Full-colour libcairo render |
| [epson.png](epson.png) | 1-bit print master |
| [epson.escpos](epson.escpos) | The 31,120-byte ESC/POS payload |

### Photographs

| File | What it shows |
|---|---|
| [photo_catalogue.png](photo_catalogue.png) | The Hebrew-language storefront page where the unit was bought |
| [photo_postscript_dump_1.jpg](photo_postscript_dump_1.jpg) | First strip of PostScript-as-text dump from CUPS's auto-discovery probes |
| [photo_postscript_dump_2.jpg](photo_postscript_dump_2.jpg) | Continuation of the same dump, including `cups_query_keyword (?MirrorPrint)`, `currentpagedevice /PageSize get`, and the alphabet of HP DesignJet paper-size constants |
| [photo_pelican_print.jpg](photo_pelican_print.jpg) | The first successful ESC/POS print: a pelican on a bicycle, with PostScript residue still attached at the top from the autocutter's previous failure to fire |
| [photo_epson_print.jpg](photo_epson_print.jpg) | The recursive self-portrait, cut cleanly at both ends, **EPSON** wordmark in white reverse on the solid black body |

---

## Trivia

- The TM-T20III's print head is 576 dots wide on 80 mm paper, but the **specified margin** brings the printable width down to 72 mm — so 576 ÷ 8 dots-per-millimetre = 72 mm exactly. Render at any width other than 576 and the printer will either pad with whitespace or truncate.
- ESC/POS dates to the early 1980s. The `GS v 0` raster image command — opcode `0x1D 0x76 0x30 m xL xH yL yH …` — uses two-byte little-endian length fields for the same reason every protocol of that era did: the 8086.
- The 31,120-byte ESC/POS payload is dominated by the bitmap (576 ÷ 8 × 432 = 31,104 bytes). The wrapping commands are sixteen bytes total. The signal-to-overhead ratio of ESC/POS is, in this regime, approximately 1944:1.
- CUPS 2.4 silently dropped automatic raw-queue support in some downstream distributions, but Ubuntu 24.04's `cups 2.4.7-1.2ubuntu7.9` retains the `application/vnd.cups-raw` MIME type and the `lp --option raw` shorthand still works exactly as in CUPS 1.x.
- The CPU on this host (**Intel Core Ultra 9 285K**) renders the entire SVG-to-1-bit-PNG pipeline in approximately the time it takes for `uv` to set up its ephemeral environment from a warm cache, which is to say, instantaneously. The printer is the slow part by four orders of magnitude.
- The user's account groups on this host are `user adm cdrom sudo dip plugdev users lpadmin docker`. Group `lp` is conspicuously absent, which is precisely why we routed everything through CUPS instead of writing to `/dev/bus/usb/003/011` directly.
