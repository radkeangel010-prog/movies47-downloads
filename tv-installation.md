# Movies47 for Samsung and LG

Version 1.11.0 is an initial **developer edition**, separate from the Android APK. Target Samsung Tizen 7+ (2023+) and LG webOS 23+ (2023+) first. Older TVs are not certified, and codecs vary by model even within these versions.

The shared interface supports panel activation, assigned M3U/Xtream playlists, Live/Movie/Series browsing, details and episode queues, resume/restart, favourites, local history, incognito and Standard/Lite/Super Lite modes. Samsung uses AVPlay; LG uses its HTML media implementation. No provider credentials are embedded in the packages.

Choose **Settings → App language** for English, French, German or Arabic. You can also choose a language on the activation screen. Arabic uses a right-to-left interface; provider titles and descriptions remain unchanged.

## Build and checks

Use the hosted `Samsung and LG validation` workflow in this repository. It installs pinned tools, runs unit and Chromium interaction tests with a local synthetic video, builds both editions, generates launcher icons from the supplied M47 SVG and packages the artifacts. Avoid local emulators and large builds on the owner's laptop.

The output contains:

- `movies47-webos-1.11.0.ipk`: LG developer installation package.
- `movies47-tizen-unsigned-1.11.0.wgt`: Samsung package **requiring developer signing before installation**.

These checks exercise the shared interface and a mocked Samsung API. They do not certify AVPlay on a Samsung TV, LG codecs, DRM, HDR or provider-specific 4K playback.

## Samsung installation

1. Install Tizen Studio, its TV extension and Samsung Certificate Extension on a development computer.
2. Enable Developer Mode on the TV and connect it through Device Manager.
3. Create an author/distributor certificate profile with the target TV's DUID. Keep the author certificate for future updates.
4. Extract the unsigned WGT (a ZIP archive) into a folder, or use `dist/tizen` from the build artifact. Repackage that folder using the signing profile, then install the signed package through Tizen Studio or `tizen install`.

The unsigned WGT is not a one-click consumer installer. Store distribution requires Samsung Seller Office submission and review.

## LG installation

1. Sign in to LG's Developer Mode app on the TV and enable Developer Mode and Key Server.
2. On the development computer, use the webOS CLI to add the TV and obtain its key (`ares-setup-device`, then `ares-novacom --device <tv> --getkey`).
3. Run `ares-install --device <tv> movies47-webos-1.11.0.ipk`, then `ares-launch --device <tv> com.movies47.tv`.
4. Pair the displayed code in the Movies47 panel. Link the new device to the customer's existing record.

Developer Mode sessions expire unless extended. Public installation and updates require LG store distribution and review.

## Remote and privacy

Arrows move focus; OK activates; Back closes the drawer/details before leaving. Down hides player controls and OK reveals them. Channel lists follow the selected category; series Next follows the current episode queue. Holding the context-menu key (or F2 in browser tests) opens item actions. Settings exposes viewing mode, history clearing, hidden-item restore, cache clearing and version details.

Incognito avoids saving new local history/progress. It does not delete earlier history, hide provider access or change the provider's connection limit. Browser storage holds the device token and assigned credentials; this is not a platform hardware-backed secret vault.

## Known boundaries

There is no inline Live preview, full timeline guide, automatic country hierarchy, DRM implementation or transcoding in this initial web edition. Short programme information depends on provider support. A direct 4K/8K file cannot be converted to lower quality on the TV. CORS, HTTP/HTTPS rules, redirects and codec support must be checked with the actual provider on real hardware. Store updates and signing accounts remain separate from Android's updater.

Official guidance: [Samsung device testing](https://developer.samsung.com/smarttv/develop/getting-started/using-sdk/tv-device.html), [Samsung AVPlay](https://developer.samsung.com/smarttv/develop/guides/multimedia/media-playback/using-avplay.html), [LG Developer Mode](https://webostv.developer.lge.com/develop/getting-started/developer-mode-app), [LG CLI](https://webostv.developer.lge.com/develop/tools/cli-dev-guide).
