# Movies47 TV installation

[Open the installation guide](tv-installation.html) for Android/Xiaomi APKs, Samsung signing and LG Developer Mode.

# Movies47 for Samsung and LG — 1.12.0

Developer editions target Samsung Tizen 7+ (2023+) and LG webOS 23+ (2023+) first. Codecs and installation support vary by model. Physical TV playback and older models are not certified by the Chromium checks.

Packages:

- `com.movies47.tv_1.12.0_all.ipk` — LG Developer Mode package.
- `movies47-tizen-unsigned-1.12.0.wgt` — Samsung package that requires your TV’s signing profile.
- `movies47-tv-projects-1.12.0.zip` — the two application folders for graphical developer tools.

The Android APK is for Android/Google TV, TV boxes, phones and tablets. Samsung Tizen and LG webOS use these separate packages.

## Installation with graphical tools

Use the [Movies47 installation guide](https://radkeangel010-prog.github.io/movies47-downloads/tv-installation.html). It includes Xiaomi APK installation and the official LG webOS Studio and Samsung Tizen TV tools. LG still requires Developer Mode and a paired key. Samsung still requires Developer Mode and a signing certificate for the target TV. Normal customer installation uses the vendor’s store after a reviewed store release; these are developer packages.

## Features

Panel activation and per-device M3U/Xtream assignments, Live TV/Movies/Series, details and episode queues, resume/restart, favourites, local history, incognito, four interface languages, and Standard/Lite/Super Lite modes. Version 1.12.0 adds an on-demand Search field, playlist problem reporting, and optional startup update notices with manual checks and observed version history. Samsung uses AVPlay; LG uses its media implementation.

Arrows move focus; OK activates; Back closes the current overlay. Down hides player controls and OK reveals them. Settings exposes language, viewing mode, privacy, cache, playlist status and updates. Incognito stops saving new local progress; providers still receive stream requests.

## Build and verification

Run the hosted `Samsung and LG validation` workflow. It runs unit and Chromium fixture checks, builds both application folders, generates icons from the supplied M47 artwork and produces the packages. Use hosted runners for builds and emulators on this project’s low-powered development laptop.

The checks cover the shared UI and a mocked AVPlay API. Real-device 4K/HDR, DRM, provider CORS/redirect behavior and model-specific codecs need hardware verification. Single 4K/8K files are not transcoded. Browser storage contains the device token and assigned credentials; it is not a hardware-backed vault. The packages contain no provider account.
