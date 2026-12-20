<div align="center">

# ⚡ Galaxy XR Forge

**Every community repo for the Samsung Galaxy XR (SM-I610) in one place: root tools, KernelSU modules, streaming drivers, app patches, ports and diagnostics.**

[![community repos](https://img.shields.io/badge/community_repos-100-orange?style=flat-square)](#catalog)
[![PRs welcome](https://img.shields.io/badge/PRs-welcome-2ea44f?style=flat-square)](#suggest-a-repo)
[![GitHub stars](https://img.shields.io/github/stars/AngelDark92/GalaxyXR-Forge?style=flat-square&label=star)](https://github.com/AngelDark92/GalaxyXR-Forge)
[![last commit](https://img.shields.io/github/last-commit/AngelDark92/GalaxyXR-Forge?style=flat-square)](https://github.com/AngelDark92/GalaxyXR-Forge/commits/main)

<sub>[🛡️ Root & Kernel](#root-kernel) · [🧩 KernelSU Modules](#kernelsu-modules) · [👁️ Face & Eye Tracking](#face-eye) · [🖥️ PC VR & Streaming](#pcvr-drivers) · [📱 App Patches & Ports](#app-patches) · [🎮 Games & Emulation](#games) · [🔧 Tools & Diagnostics](#tools) · [🧪 Apps & Samples](#apps-samples) · [🏗️ Foundations & Upstreams](#foundations) · [🤖 Official Android XR SDK & samples](#official-android-xr)</sub>

⭐ **[Star this repo](https://github.com/AngelDark92/GalaxyXR-Forge)** — it helps other Galaxy XR owners find the index.

📰 **[News](https://angeldark92.github.io/GalaxyXR-Forge/#news)** — releases, guides and site updates from the community.

</div>

---

Community-maintained index of projects built for the **Samsung Galaxy XR** (`SM-I610`, Android XR): root and kernel tooling, KernelSU modules, PC VR streaming drivers, patched and ported apps, emulation, and diagnostics. Curated `2026-12-20` — 100 repos in 10 groups.

<a id="catalog"></a>

<a id="root-kernel"></a>

## 🛡️ Root & Kernel

> Root the headset and keep it: managers, loaders and kernel research.

| Repository | What it does |
| --- | --- |
| **[4uva4ek/KernelSU-GXR](https://github.com/4uva4ek/KernelSU-GXR)**<br>![stars](https://img.shields.io/github/stars/4uva4ek/KernelSU-GXR?style=flat-square) ![release](https://img.shields.io/github/v/release/4uva4ek/KernelSU-GXR?include_prereleases&style=flat-square&label=release) | KernelSU manager and daemon built for the Galaxy XR: module installer and signed self-update. |
| **[AngelDark92/GXR-Distortion-Profile](https://github.com/AngelDark92/GXR-Distortion-Profile)**<br>![stars](https://img.shields.io/github/stars/AngelDark92/GXR-Distortion-Profile?style=flat-square) | Distortion profile pulled from the GXR with tool to visualize points and lattice against a quad. |
| **[booinspace/galaxyxr-root](https://github.com/booinspace/galaxyxr-root)**<br>![stars](https://img.shields.io/github/stars/booinspace/galaxyxr-root?style=flat-square) | Root exploit for AZJ2 firmware using DirtyFrag CVE-2026-43284 |
| **[compdoge/gxr-ghostlock](https://github.com/compdoge/gxr-ghostlock)**<br>![stars](https://img.shields.io/github/stars/compdoge/gxr-ghostlock?style=flat-square) | GhostLock (CVE-2026-43499) root port for firmware AZF3: source, runbook and prebuilt binaries. |
| **[diabl0w/DFRoot](https://github.com/diabl0w/DFRoot)**<br>![stars](https://img.shields.io/github/stars/diabl0w/DFRoot?style=flat-square) ![release](https://img.shields.io/github/v/release/diabl0w/DFRoot?include_prereleases&style=flat-square&label=release) | Kernel-module loader that loads KernelSU-GXR without flashing a boot image. |
| **[lightofmysoul/galaxyxr-audio](https://github.com/lightofmysoul/galaxyxr-audio)**<br>![stars](https://img.shields.io/github/stars/lightofmysoul/galaxyxr-audio?style=flat-square) | Mainline Linux sound card setup for Galaxy XR: AudioReach topology, ALSA UCM and CS35L45 calibration. |
| **[lightofmysoul/galaxyxr-ubuntu-builder](https://github.com/lightofmysoul/galaxyxr-ubuntu-builder)**<br>![stars](https://img.shields.io/github/stars/lightofmysoul/galaxyxr-ubuntu-builder?style=flat-square) ![release](https://img.shields.io/github/v/release/lightofmysoul/galaxyxr-ubuntu-builder?include_prereleases&style=flat-square&label=release) | Builds Ubuntu images that boot on Galaxy XR through XrBoot. |
| **[lightofmysoul/samsung_kernel_galaxy_xr](https://github.com/lightofmysoul/samsung_kernel_galaxy_xr)**<br>![stars](https://img.shields.io/github/stars/lightofmysoul/samsung_kernel_galaxy_xr?style=flat-square) | Galaxy XR (SM-I610) kernel source drops, one commit per firmware version. |
| **[zeee2/galaxyXR-boundary-radius](https://github.com/zeee2/galaxyXR-boundary-radius)**<br>![stars](https://img.shields.io/github/stars/zeee2/galaxyXR-boundary-radius?style=flat-square) ![release](https://img.shields.io/github/v/release/zeee2/galaxyXR-boundary-radius?include_prereleases&style=flat-square&label=release) | Runtime circular boundary radius control for Samsung Galaxy XR (SM-I610) via KernelSU WebUI—no metamodule, no system mount (skip_mount), and no… |

<a id="kernelsu-modules"></a>

## 🧩 KernelSU Modules

> Runtime device patches for tracking, haptics and thermals; every package installs disabled.

| Repository | What it does |
| --- | --- |
| **[4uva4ek/galaxyxr-modules](https://github.com/4uva4ek/galaxyxr-modules)**<br>![stars](https://img.shields.io/github/stars/4uva4ek/galaxyxr-modules?style=flat-square) | Controller Suite whitening and timestamp fixes, haptics, OpenXR QUALITY, OTA control and SystemUI optimization modules. |
| **[aali195/gxr-root-modules](https://github.com/aali195/gxr-root-modules)**<br>![stars](https://img.shields.io/github/stars/aali195/gxr-root-modules?style=flat-square) ![release](https://img.shields.io/github/v/release/aali195/gxr-root-modules?include_prereleases&style=flat-square&label=release) | KernelSU modules for Galaxy XR, including a head-tracking fallback and a QuestLHSync camera relay. |
| **[BlueScorpioVR/galaxyxr-modules](https://github.com/BlueScorpioVR/galaxyxr-modules)**<br>![stars](https://img.shields.io/github/stars/BlueScorpioVR/galaxyxr-modules?style=flat-square) | Experimental personal KernelSU modules for the Galaxy XR. |
| **[booinspace/galaxyxr-modules](https://github.com/booinspace/galaxyxr-modules)**<br>![stars](https://img.shields.io/github/stars/booinspace/galaxyxr-modules?style=flat-square) | Modules for AZJ2 firmware |
| **[BreadDoesStuff/galaxy-xr-modules](https://github.com/BreadDoesStuff/galaxy-xr-modules)**<br>![stars](https://img.shields.io/github/stars/BreadDoesStuff/galaxy-xr-modules?style=flat-square) | Fan control, passthrough anywhere, camera debug stream and mic gain modules. |
| **[compdoge/gxr-ksu-modules](https://github.com/compdoge/gxr-ksu-modules)**<br>![stars](https://img.shields.io/github/stars/compdoge/gxr-ksu-modules?style=flat-square) | KernelSU module source for the Galaxy XR: add it in the manager's Sources screen. |

<a id="face-eye"></a>

## 👁️ Face & Eye Tracking

> Face and eye tracking for PC VR: relays, bridges and fixes.

| Repository | What it does |
| --- | --- |
| **[compdoge/gxr-face-bridge](https://github.com/compdoge/gxr-face-bridge)**<br>![stars](https://img.shields.io/github/stars/compdoge/gxr-face-bridge?style=flat-square) ![release](https://img.shields.io/github/v/release/compdoge/gxr-face-bridge?include_prereleases&style=flat-square&label=release) | OpenXR face-tracking bridge for Steam Link VR on the Galaxy XR. |
| **[compdoge/gxr-root-ft](https://github.com/compdoge/gxr-root-ft)**<br>![stars](https://img.shields.io/github/stars/compdoge/gxr-root-ft?style=flat-square) ![release](https://img.shields.io/github/v/release/compdoge/gxr-root-ft?include_prereleases&style=flat-square&label=release) | Headset-side face and eye relay plus a KernelSU module for PC VR face tracking. |
| **[compdoge/LinkFT](https://github.com/compdoge/LinkFT)**<br>![stars](https://img.shields.io/github/stars/compdoge/LinkFT?style=flat-square) ![release](https://img.shields.io/github/v/release/compdoge/LinkFT?include_prereleases&style=flat-square&label=release) | Maps the five transported Galaxy XR tongue values to the VRCFT unified expressions TongueOut, TongueLeft, TongueRight, TongueUp, and TongueDown. |
| **[compdoge/VRCFT-ALVR-UE](https://github.com/compdoge/VRCFT-ALVR-UE)**<br>![stars](https://img.shields.io/github/stars/compdoge/VRCFT-ALVR-UE?style=flat-square) ![release](https://img.shields.io/github/v/release/compdoge/VRCFT-ALVR-UE?include_prereleases&style=flat-square&label=release) | VRCFaceTracking module that receives ALVR eye and face tracking on the PC. |
| **[compdoge/VRCFT-GalaxyXR-Root-FT](https://github.com/compdoge/VRCFT-GalaxyXR-Root-FT)**<br>![stars](https://img.shields.io/github/stars/compdoge/VRCFT-GalaxyXR-Root-FT?style=flat-square) ![release](https://img.shields.io/github/v/release/compdoge/VRCFT-GalaxyXR-Root-FT?include_prereleases&style=flat-square&label=release) | VRCFaceTracking module that reads Galaxy XR root face and eye tracking from gxr-root-ft without ALVR. |
| **[SinonVT/GalaxyXR-EyeTracking-Fix-Virtual-Desktop](https://github.com/SinonVT/GalaxyXR-EyeTracking-Fix-Virtual-Desktop)**<br>![stars](https://img.shields.io/github/stars/SinonVT/GalaxyXR-EyeTracking-Fix-Virtual-Desktop?style=flat-square) ![release](https://img.shields.io/github/v/release/SinonVT/GalaxyXR-EyeTracking-Fix-Virtual-Desktop?include_prereleases&style=flat-square&label=release) | Fixes eye-gaze drift on head tilt in Virtual Desktop's VRCFaceTracking module. |

<a id="pcvr-drivers"></a>

## 🖥️ PC VR & Streaming

> SteamVR drivers, streaming stacks and PC-side VR tooling for the XR.

| Repository | What it does |
| --- | --- |
| **[4uva4ek/galaxy-xr-game-link](https://github.com/4uva4ek/galaxy-xr-game-link)**<br>![stars](https://img.shields.io/github/stars/4uva4ek/galaxy-xr-game-link?style=flat-square) ![release](https://img.shields.io/github/v/release/4uva4ek/galaxy-xr-game-link?include_prereleases&style=flat-square&label=release) | Patched Samsung Game Link (XR Link) PC driver for the Galaxy XR, with crash fixes. |
| **[4uva4ek/xr-summary-overlay](https://github.com/4uva4ek/xr-summary-overlay)**<br>![stars](https://img.shields.io/github/stars/4uva4ek/xr-summary-overlay?style=flat-square) ![release](https://img.shields.io/github/v/release/4uva4ek/xr-summary-overlay?include_prereleases&style=flat-square&label=release) | Windows tool showing Galaxy XR telemetry in the SteamVR dashboard. |
| **[AngelDark92/GalaxyXR-Driver](https://github.com/AngelDark92/GalaxyXR-Driver)**<br>![stars](https://img.shields.io/github/stars/AngelDark92/GalaxyXR-Driver?style=flat-square) ![release](https://img.shields.io/github/v/release/AngelDark92/GalaxyXR-Driver?include_prereleases&style=flat-square&label=release) | SteamVR driver: native headset identity, controller and throw fixes, image processing; Companion GUI. |
| **[AngelDark92/steamlink-androidxr-patched](https://github.com/AngelDark92/steamlink-androidxr-patched)**<br>![stars](https://img.shields.io/github/stars/AngelDark92/steamlink-androidxr-patched?style=flat-square) ![release](https://img.shields.io/github/v/release/AngelDark92/steamlink-androidxr-patched?include_prereleases&style=flat-square&label=release) | Already patched SteamLink apks to be used in tandem with the Galaxy XR driver. |
| **[BlueScorpioVR/androidInputForwarder](https://github.com/BlueScorpioVR/androidInputForwarder)**<br>![stars](https://img.shields.io/github/stars/BlueScorpioVR/androidInputForwarder?style=flat-square) ![release](https://img.shields.io/github/v/release/BlueScorpioVR/androidInputForwarder?include_prereleases&style=flat-square&label=release) | Root-only app forwarding a Bluetooth controller, keyboard and mouse to an Apollo PC. |
| **[DienerTech/vectorxr](https://github.com/DienerTech/vectorxr)**<br>![stars](https://img.shields.io/github/stars/DienerTech/vectorxr?style=flat-square) ![release](https://img.shields.io/github/v/release/DienerTech/vectorxr?include_prereleases&style=flat-square&label=release) | Windows OpenXR layer and app for stereo depth, pivot and foveated-rendering tuning. |
| **[djules75/OFXR-Bridge](https://github.com/djules75/OFXR-Bridge)**<br>![stars](https://img.shields.io/github/stars/djules75/OFXR-Bridge?style=flat-square) ![release](https://img.shields.io/github/v/release/djules75/OFXR-Bridge?include_prereleases&style=flat-square&label=release) | OFXR fork adding 2X/3X frame generation, DLSS Hybrid, D3D11/Vulkan and Linux support. |
| **[elliotttate/OFXR-Bridge](https://github.com/elliotttate/OFXR-Bridge)**<br>![stars](https://img.shields.io/github/stars/elliotttate/OFXR-Bridge?style=flat-square) ![release](https://img.shields.io/github/v/release/elliotttate/OFXR-Bridge?include_prereleases&style=flat-square&label=release) | OFXR fork adding native DLSS-G frame generation, adaptive presenter pacing and per-game controls. |
| **[Gilleece/moonlight-android-xr](https://github.com/Gilleece/moonlight-android-xr)**<br>![stars](https://img.shields.io/github/stars/Gilleece/moonlight-android-xr?style=flat-square) ![release](https://img.shields.io/github/v/release/Gilleece/moonlight-android-xr?include_prereleases&style=flat-square&label=release) | Moonlight fork: native OpenXR client with on-headset 2D-to-3D conversion. |
| **[mbucchia/PimaxMagic4All](https://github.com/mbucchia/PimaxMagic4All)**<br>![stars](https://img.shields.io/github/stars/mbucchia/PimaxMagic4All?style=flat-square) ![release](https://img.shields.io/github/v/release/mbucchia/PimaxMagic4All?include_prereleases&style=flat-square&label=release) | Brings Pimax dynamic foveated rendering to non-Pimax headsets in SteamVR apps. |
| **[Mr-Nlce/PCVR-Mods-Installer-Hub](https://github.com/Mr-Nlce/PCVR-Mods-Installer-Hub)**<br>![stars](https://img.shields.io/github/stars/Mr-Nlce/PCVR-Mods-Installer-Hub?style=flat-square) ![release](https://img.shields.io/github/v/release/Mr-Nlce/PCVR-Mods-Installer-Hub?include_prereleases&style=flat-square&label=release) | Portable installer and launcher for publicly available PC VR game mods. |
| **[Nyabsi/OpenVR-SpaceOverride](https://github.com/Nyabsi/OpenVR-SpaceOverride)**<br>![stars](https://img.shields.io/github/stars/Nyabsi/OpenVR-SpaceOverride?style=flat-square) | Uses Lighthouse devices on non-Lighthouse headsets like the Galaxy XR. |
| **[ReverVR/OFXR-Bridge-Rever](https://github.com/ReverVR/OFXR-Bridge-Rever)**<br>![stars](https://img.shields.io/github/stars/ReverVR/OFXR-Bridge-Rever?style=flat-square) | Rever VR OFXR fork adding an opt-in binding queue for DLSS-NR layers on every OpenXR runtime. |
| **[shinyflvre/OpenVR-SpaceSync](https://github.com/shinyflvre/OpenVR-SpaceSync)**<br>![stars](https://img.shields.io/github/stars/shinyflvre/OpenVR-SpaceSync?style=flat-square) | Syncs Lighthouse devices to an SLAM headset's pose in SteamVR (Follow SLAM HMD mode). |
| **[Terminal-ennui/galaxy-xr-alvr-pyrowave-444](https://github.com/Terminal-ennui/galaxy-xr-alvr-pyrowave-444)**<br>![stars](https://img.shields.io/github/stars/Terminal-ennui/galaxy-xr-alvr-pyrowave-444?style=flat-square) | Full-chroma 4:4:4 wireless PC VR streaming via patched ALVR and the PyroWave codec. |
| **[Terminal-ennui/Galaxy_XR_ALVR_USB](https://github.com/Terminal-ennui/Galaxy_XR_ALVR_USB)**<br>![stars](https://img.shields.io/github/stars/Terminal-ennui/Galaxy_XR_ALVR_USB?style=flat-square) ![release](https://img.shields.io/github/v/release/Terminal-ennui/Galaxy_XR_ALVR_USB?include_prereleases&style=flat-square&label=release) | Streams SteamVR over USB 3 using stock ALVR 20.14.1 with a patched headset client. |
| **[tig3rmast3r/OFXR-Bridge](https://github.com/tig3rmast3r/OFXR-Bridge)**<br>![stars](https://img.shields.io/github/stars/tig3rmast3r/OFXR-Bridge?style=flat-square) ![release](https://img.shields.io/github/v/release/tig3rmast3r/OFXR-Bridge?include_prereleases&style=flat-square&label=release) | Original OFXR Bridge: experimental OpenXR layer inserting optical-flow frames between rendered VR frames. |
| **[timkhronos/CustomHeadsetOpenVrGxR](https://github.com/timkhronos/CustomHeadsetOpenVrGxR)**<br>![stars](https://img.shields.io/github/stars/timkhronos/CustomHeadsetOpenVrGxR?style=flat-square) ![release](https://img.shields.io/github/v/release/timkhronos/CustomHeadsetOpenVrGxR?include_prereleases&style=flat-square&label=release) | Original Galaxy XR SteamVR driver fork: pose fixes, colour pipeline, distortion tuner. |
| **[wooyounsoft/WYGxrControllerFix](https://github.com/wooyounsoft/WYGxrControllerFix)**<br>![stars](https://img.shields.io/github/stars/wooyounsoft/WYGxrControllerFix?style=flat-square) ![release](https://img.shields.io/github/v/release/wooyounsoft/WYGxrControllerFix?include_prereleases&style=flat-square&label=release) | SteamVR add-on that tunes Samsung Galaxy XR controllers for PCVR through Virtual Desktop. |

<a id="app-patches"></a>

## 📱 App Patches & Ports

> Quest and PICO apps patched or converted to run natively on Android XR.

| Repository | What it does |
| --- | --- |
| **[4uva4ek/galaxyxr-steamlink-patches](https://github.com/4uva4ek/galaxyxr-steamlink-patches)**<br>![stars](https://img.shields.io/github/stars/4uva4ek/galaxyxr-steamlink-patches?style=flat-square) ![release](https://img.shields.io/github/v/release/4uva4ek/galaxyxr-steamlink-patches?include_prereleases&style=flat-square&label=release) | Morphe patch source for Steam Link VR on Galaxy XR: controller velocity, pose extrapolation, Shizuku HAL tracking. |
| **[4uva4ek/overport-galaxyxr](https://github.com/4uva4ek/overport-galaxyxr)**<br>![stars](https://img.shields.io/github/stars/4uva4ek/overport-galaxyxr?style=flat-square) ![release](https://img.shields.io/github/v/release/4uva4ek/overport-galaxyxr?include_prereleases&style=flat-square&label=release) | APK converter with a Galaxy XR preset: 3552x3840 per eye, BOOST, 90 Hz, Unity EGL fix. |
| **[AngelDark92/xr-porting-hub](https://github.com/AngelDark92/xr-porting-hub)**<br>![stars](https://img.shields.io/github/stars/AngelDark92/xr-porting-hub?style=flat-square) ![release](https://img.shields.io/github/v/release/AngelDark92/xr-porting-hub?include_prereleases&style=flat-square&label=release) | Morphe patches for Steam Link VR on Galaxy XR: resolution, colour, mic, tracking, face bridge. |
| **[logkim1/4XVR-GalaxyXR](https://github.com/logkim1/4XVR-GalaxyXR)**<br>![stars](https://img.shields.io/github/stars/logkim1/4XVR-GalaxyXR?style=flat-square) ![release](https://img.shields.io/github/v/release/logkim1/4XVR-GalaxyXR?include_prereleases&style=flat-square&label=release) | 4XVR video player patched for GXR: HDR tone mapping, memory fix, subtitle controls. |
| **[Molier/openxr-dispatcher-open](https://github.com/Molier/openxr-dispatcher-open)**<br>![stars](https://img.shields.io/github/stars/Molier/openxr-dispatcher-open?style=flat-square) | Open-source drop-in replacement for the closed OpenXR dispatcher in converted Quest apps. |
| **[RikuKunMS2/morphe-youtube-xr-patches](https://github.com/RikuKunMS2/morphe-youtube-xr-patches)**<br>![stars](https://img.shields.io/github/stars/RikuKunMS2/morphe-youtube-xr-patches?style=flat-square) ![release](https://img.shields.io/github/v/release/RikuKunMS2/morphe-youtube-xr-patches?include_prereleases&style=flat-square&label=release) | Patches for YouTube XR (Android XR / Snapdragon XR headsets), for use with Morphe — an independent, unaffiliated project. |
| **[SinonVT/GalaxyXR-VLC](https://github.com/SinonVT/GalaxyXR-VLC)**<br>![stars](https://img.shields.io/github/stars/SinonVT/GalaxyXR-VLC?style=flat-square) ![release](https://img.shields.io/github/v/release/SinonVT/GalaxyXR-VLC?include_prereleases&style=flat-square&label=release) | VLC for Android build with an on-screen back button for Galaxy XR hand tracking. |

<a id="games"></a>

## 🎮 Games & Emulation

> Games running on the headset or beside it.

| Repository | What it does |
| --- | --- |
| **[Droid-Deck/DroidDeck](https://github.com/Droid-Deck/DroidDeck)**<br>![stars](https://img.shields.io/github/stars/Droid-Deck/DroidDeck?style=flat-square) ![release](https://img.shields.io/github/v/release/Droid-Deck/DroidDeck?include_prereleases&style=flat-square&label=release) | SteamOS-style Android runtime with an experimental Android XR mode; SteamVR and Galaxy XR controllers tested on device. |
| **[evertec82/AstroQuest](https://github.com/evertec82/AstroQuest)**<br>![stars](https://img.shields.io/github/stars/evertec82/AstroQuest?style=flat-square) ![release](https://img.shields.io/github/v/release/evertec82/AstroQuest?include_prereleases&style=flat-square&label=release) | ASTRO BOT Rescue Mission via shadPS4 on standalone headsets and PC VR. |
| **[evertec82/power-moon-vr](https://github.com/evertec82/power-moon-vr)**<br>![stars](https://img.shields.io/github/stars/evertec82/power-moon-vr?style=flat-square) ![release](https://img.shields.io/github/v/release/evertec82/power-moon-vr?include_prereleases&style=flat-square&label=release) | Super Mario Odyssey VR Mod. |
| **[RJNY/Obtainium-Emulation-Pack](https://github.com/RJNY/Obtainium-Emulation-Pack)**<br>![stars](https://img.shields.io/github/stars/RJNY/Obtainium-Emulation-Pack?style=flat-square) ![release](https://img.shields.io/github/v/release/RJNY/Obtainium-Emulation-Pack?include_prereleases&style=flat-square&label=release) | Obtainium import list bundling Android emulator apps for one-shot install. |
| **[Shift-Foundry/project-hazard](https://github.com/Shift-Foundry/project-hazard)**<br>![stars](https://img.shields.io/github/stars/Shift-Foundry/project-hazard?style=flat-square) | Room-scale mixed-reality roguelite for Android XR glasses, including Galaxy XR. |
| **[WinlatorXR/WinlatorXR](https://github.com/WinlatorXR/WinlatorXR)**<br>![stars](https://img.shields.io/github/stars/WinlatorXR/WinlatorXR?style=flat-square) | Windows x86 games and apps emulator for standalone Android XR headsets. |

<a id="tools"></a>

## 🔧 Tools & Diagnostics

> Diagnostics, sensors, capture and utility tools for the headset.

| Repository | What it does |
| --- | --- |
| **[4uva4ek/apk-uploader](https://github.com/4uva4ek/apk-uploader)**<br>![stars](https://img.shields.io/github/stars/4uva4ek/apk-uploader?style=flat-square) ![release](https://img.shields.io/github/v/release/4uva4ek/apk-uploader?include_prereleases&style=flat-square&label=release) | Android app that installs APKs and game caches on Galaxy XR over ADB. |
| **[aali195/gxr-tools](https://github.com/aali195/gxr-tools)**<br>![stars](https://img.shields.io/github/stars/aali195/gxr-tools?style=flat-square) ![release](https://img.shields.io/github/v/release/aali195/gxr-tools?include_prereleases&style=flat-square&label=release) | GXR Profiler telemetry recording, plus GXR Manager diagnostics, apps, files and settings tools with confirmation-gated device changes. |
| **[aali195/steamvr-addon-manager](https://github.com/aali195/steamvr-addon-manager)**<br>![stars](https://img.shields.io/github/stars/aali195/steamvr-addon-manager?style=flat-square) ![release](https://img.shields.io/github/v/release/aali195/steamvr-addon-manager?include_prereleases&style=flat-square&label=release) | A lightweight Windows tool for managing SteamVR drivers and startup overlays by editing SteamVR's config files (before SteamVR is run). |
| **[AmeChanRain/MicDotDisabler](https://github.com/AmeChanRain/MicDotDisabler)**<br>![stars](https://img.shields.io/github/stars/AmeChanRain/MicDotDisabler?style=flat-square) | Hides the Android privacy indicator dot, built for Android XR devices. |
| **[AngelDark92/SteamVRColourLab](https://github.com/AngelDark92/SteamVRColourLab)**<br>![stars](https://img.shields.io/github/stars/AngelDark92/SteamVRColourLab?style=flat-square) ![release](https://img.shields.io/github/v/release/AngelDark92/SteamVRColourLab?include_prereleases&style=flat-square&label=release) | In-headset colour test suite: gradients, dark scenes, 8-bit vs 10-bit comparison. |
| **[anthkeller/GalaxyXR-CameraProbe](https://github.com/anthkeller/GalaxyXR-CameraProbe)**<br>![stars](https://img.shields.io/github/stars/anthkeller/GalaxyXR-CameraProbe?style=flat-square) | Camera2 probe app for Galaxy XR's cameras with YUV capture, experimental DEPTH16 and ADB export. |
| **[CurvSurf/PointCloudRecorder-GalaxyXR](https://github.com/CurvSurf/PointCloudRecorder-GalaxyXR)**<br>![stars](https://img.shields.io/github/stars/CurvSurf/PointCloudRecorder-GalaxyXR?style=flat-square) | Records point clouds from Galaxy XR ARCore depth maps. |
| **[dli7319/galaxy-xr-rx-qr-code-generator](https://github.com/dli7319/galaxy-xr-rx-qr-code-generator)**<br>![stars](https://img.shields.io/github/stars/dli7319/galaxy-xr-rx-qr-code-generator?style=flat-square) | Generates the QR code for Galaxy XR prescription (RX) lens inserts. |
| **[ImranR98/Obtainium](https://github.com/ImranR98/Obtainium)**<br>![stars](https://img.shields.io/github/stars/ImranR98/Obtainium?style=flat-square) ![release](https://img.shields.io/github/v/release/ImranR98/Obtainium?include_prereleases&style=flat-square&label=release) | Android app updater that installs and tracks APKs straight from their sources. |
| **[lightofmysoul/galaxyxr-mini-tools](https://github.com/lightofmysoul/galaxyxr-mini-tools)**<br>![stars](https://img.shields.io/github/stars/lightofmysoul/galaxyxr-mini-tools?style=flat-square) | Root C tools for Galaxy XR: map super partitions, mount encrypted data, read RPMB, turn display panels off. |
| **[perillamint/galaxy-xr-lenscal](https://github.com/perillamint/galaxy-xr-lenscal)**<br>![stars](https://img.shields.io/github/stars/perillamint/galaxy-xr-lenscal?style=flat-square) | Lens calibration QR builder for Galaxy XR. |
| **[ryush00/GXRAwake](https://github.com/ryush00/GXRAwake)**<br>![stars](https://img.shields.io/github/stars/ryush00/GXRAwake?style=flat-square) ![release](https://img.shields.io/github/v/release/ryush00/GXRAwake?include_prereleases&style=flat-square&label=release) | Accessibility app that auto-confirms Galaxy XR's eyes-monitor sleep prompt. |
| **[tw0b33rs/xr-native-sensor-access](https://github.com/tw0b33rs/xr-native-sensor-access)**<br>![stars](https://img.shields.io/github/stars/tw0b33rs/xr-native-sensor-access?style=flat-square) | Raw low-latency IMU sensor access for Galaxy XR apps (NDK/C++ sample). |
| **[whyorean/AuroraStore](https://github.com/whyorean/AuroraStore)**<br>![stars](https://img.shields.io/github/stars/whyorean/AuroraStore?style=flat-square) | Google Play client: search, download and update Play apps and APKs on device. |

<a id="apps-samples"></a>

## 🧪 Apps & Samples

> Small apps, players and dev samples built for the XR.

| Repository | What it does |
| --- | --- |
| **[andreylukin/mind-castle](https://github.com/andreylukin/mind-castle)**<br>![stars](https://img.shields.io/github/stars/andreylukin/mind-castle?style=flat-square) | Streams Mac windows into the Galaxy XR over USB. |
| **[BlueScorpioVR/ScreenStreamerXR](https://github.com/BlueScorpioVR/ScreenStreamerXR)**<br>![stars](https://img.shields.io/github/stars/BlueScorpioVR/ScreenStreamerXR?style=flat-square) ![release](https://img.shields.io/github/v/release/BlueScorpioVR/ScreenStreamerXR?include_prereleases&style=flat-square&label=release) | Android XR screen-streaming app for Twitch, YouTube, custom RTMP and OmniStream, with chat, alerts and recording. |
| **[booinspace/galaxyxr-custom-home](https://github.com/booinspace/galaxyxr-custom-home)**<br>![stars](https://img.shields.io/github/stars/booinspace/galaxyxr-custom-home?style=flat-square) ![release](https://img.shields.io/github/v/release/booinspace/galaxyxr-custom-home?include_prereleases&style=flat-square&label=release) | Black Home Space environment for Galaxy XR using the launcher environment slot; no root needed. |
| **[dongridong/Galaxy_for_teleoperation](https://github.com/dongridong/Galaxy_for_teleoperation)**<br>![stars](https://img.shields.io/github/stars/dongridong/Galaxy_for_teleoperation?style=flat-square) | Unity app for Galaxy XR that streams HMD, hand-joint and controller poses to a PC over TCP for robot teleoperation. |
| **[hyunaseo/OpenAI-for-Galaxy-XR](https://github.com/hyunaseo/OpenAI-for-Galaxy-XR)**<br>![stars](https://img.shields.io/github/stars/hyunaseo/OpenAI-for-Galaxy-XR?style=flat-square) | Showcase: passthrough capture with OpenAI multimodal voice queries on Galaxy XR. |
| **[HyunsooleePG/GalaxyXR_Passthrough_WebCamTexture](https://github.com/HyunsooleePG/GalaxyXR_Passthrough_WebCamTexture)**<br>![stars](https://img.shields.io/github/stars/HyunsooleePG/GalaxyXR_Passthrough_WebCamTexture?style=flat-square) | Unity sample: access the passthrough camera texture on Galaxy XR. |
| **[Jax-Danger/Godot-Samsung-XR](https://github.com/Jax-Danger/Godot-Samsung-XR)**<br>![stars](https://img.shields.io/github/stars/Jax-Danger/Godot-Samsung-XR?style=flat-square) | Godot 4 passthrough starter project and OpenXR setup guide for Galaxy XR. |
| **[mathewvarghesemanu/android-xr-immersive-video-player](https://github.com/mathewvarghesemanu/android-xr-immersive-video-player)**<br>![stars](https://img.shields.io/github/stars/mathewvarghesemanu/android-xr-immersive-video-player?style=flat-square) | 180° SBS 3D VR video player for Galaxy XR with pitch reposition. |
| **[MinJunKang/GalaxyXR-360](https://github.com/MinJunKang/GalaxyXR-360)**<br>![stars](https://img.shields.io/github/stars/MinJunKang/GalaxyXR-360?style=flat-square) | Pipeline that generates 360° video and photos, plus the Calm 360 Jetpack XR player for Galaxy XR. |
| **[TakahiroMiyaura/AndroidXR-UnityTemplates](https://github.com/TakahiroMiyaura/AndroidXR-UnityTemplates)**<br>![stars](https://img.shields.io/github/stars/TakahiroMiyaura/AndroidXR-UnityTemplates?style=flat-square) ![release](https://img.shields.io/github/v/release/TakahiroMiyaura/AndroidXR-UnityTemplates?include_prereleases&style=flat-square&label=release) | Unity CLI project templates for Android XR and Galaxy XR with OpenXR, passthrough and MRTK3 variants. |
| **[Zinthorr/Zinthorrs-World](https://github.com/Zinthorr/Zinthorrs-World)**<br>![stars](https://img.shields.io/github/stars/Zinthorr/Zinthorrs-World?style=flat-square) | WebXR 3D Earth and 360° Street View explorer built for Galaxy XR. |

<a id="foundations"></a>

## 🏗️ Foundations & Upstreams

> The base projects everything above builds on.

| Repository | What it does |
| --- | --- |
| **[compdoge/gxr-pogo-pd-patch](https://github.com/compdoge/gxr-pogo-pd-patch)**<br>![stars](https://img.shields.io/github/stars/compdoge/gxr-pogo-pd-patch?style=flat-square) | Unofficial scripts and research for an owned Galaxy XR (SM-I610). |
| **[CreoleVR/QuestLHSync](https://github.com/CreoleVR/QuestLHSync)**<br>![stars](https://img.shields.io/github/stars/CreoleVR/QuestLHSync?style=flat-square) ![release](https://img.shields.io/github/v/release/CreoleVR/QuestLHSync?include_prereleases&style=flat-square&label=release) | QuestLHSync project aligning Lighthouse devices to a headset's own camera tracking, with Galaxy XR support. |
| **[diabl0w/KernelSU](https://github.com/diabl0w/KernelSU)**<br>![stars](https://img.shields.io/github/stars/diabl0w/KernelSU?style=flat-square) ![release](https://img.shields.io/github/v/release/diabl0w/KernelSU?include_prereleases&style=flat-square&label=release) | KernelSU fork with the samsung-v1.0 branch that KernelSU-GXR builds on. |
| **[GodotVR/godot_openxr_vendors](https://github.com/GodotVR/godot_openxr_vendors)**<br>![stars](https://img.shields.io/github/stars/GodotVR/godot_openxr_vendors?style=flat-square) | Godot 4 OpenXR vendors plugin, including the Android XR extensions used on Galaxy XR. |
| **[JICA98/Bachata-S4](https://github.com/JICA98/Bachata-S4)**<br>![stars](https://img.shields.io/github/stars/JICA98/Bachata-S4?style=flat-square) ![release](https://img.shields.io/github/v/release/JICA98/Bachata-S4?include_prereleases&style=flat-square&label=release) | Bachata S4 releases, compatibility reports, and public community portal |
| **[MorpheApp/morphe-manager](https://github.com/MorpheApp/morphe-manager)**<br>![stars](https://img.shields.io/github/stars/MorpheApp/morphe-manager?style=flat-square) ![release](https://img.shields.io/github/v/release/MorpheApp/morphe-manager?include_prereleases&style=flat-square&label=release) | The on-device Morphe patcher that applies .mpp patch bundles. |
| **[MorpheApp/morphe-patches](https://github.com/MorpheApp/morphe-patches)**<br>![stars](https://img.shields.io/github/stars/MorpheApp/morphe-patches?style=flat-square) ![release](https://img.shields.io/github/v/release/MorpheApp/morphe-patches?include_prereleases&style=flat-square&label=release) | Morphe's base patch library; the groundwork for Galaxy XR patch bundles. |
| **[ovrport/app](https://github.com/ovrport/app)**<br>![stars](https://img.shields.io/github/stars/ovrport/app?style=flat-square) ![release](https://img.shields.io/github/v/release/ovrport/app?include_prereleases&style=flat-square&label=release) | Upstream Overport: patches Quest-targeting Android games; base of the Galaxy XR fork. |
| **[sboys3/CustomHeadsetOpenVR](https://github.com/sboys3/CustomHeadsetOpenVR)**<br>![stars](https://img.shields.io/github/stars/sboys3/CustomHeadsetOpenVR?style=flat-square) ![release](https://img.shields.io/github/v/release/sboys3/CustomHeadsetOpenVR?include_prereleases&style=flat-square&label=release) | Base custom-headset SteamVR driver framework; both Galaxy XR drivers fork from it. |
| **[shadps4-emu/shadPS4](https://github.com/shadps4-emu/shadPS4)**<br>![stars](https://img.shields.io/github/stars/shadps4-emu/shadPS4?style=flat-square) ![release](https://img.shields.io/github/v/release/shadps4-emu/shadPS4?include_prereleases&style=flat-square&label=release) | PlayStation 4 emulator; the base the headset PS4 porting projects build on. |
| **[Terminal-ennui/pyrowave](https://github.com/Terminal-ennui/pyrowave)**<br>![stars](https://img.shields.io/github/stars/Terminal-ennui/pyrowave?style=flat-square) | PyroWave wavelet codec fork used by the headset's ALVR 4:4:4 streaming builds. |
| **[Vauzi-17/mesa-tu8](https://github.com/Vauzi-17/mesa-tu8)**<br>![stars](https://img.shields.io/github/stars/Vauzi-17/mesa-tu8?style=flat-square) | Turnip (Mesa) Vulkan driver build used by the headset emulation stack. |
| **[zenithblue-oss/shadps4-arm64](https://github.com/zenithblue-oss/shadps4-arm64)**<br>![stars](https://img.shields.io/github/stars/zenithblue-oss/shadps4-arm64?style=flat-square) | ARM64 shadPS4 build with FEX integration that runs on the headset itself. |

<a id="official-android-xr"></a>

## 🤖 Official Android XR SDK & samples

> Google's own Android XR SDKs, engine plugins and sample apps. Not Galaxy XR-specific, but they run on it.

| Repository | What it does |
| --- | --- |
| **[android-xr/android-xr-interaction-framework-core](https://github.com/android-xr/android-xr-interaction-framework-core)**<br>![stars](https://img.shields.io/github/stars/android-xr/android-xr-interaction-framework-core?style=flat-square) ![release](https://img.shields.io/github/v/release/android-xr/android-xr-interaction-framework-core?include_prereleases&style=flat-square&label=release) | Android XR Interaction Framework core library for OpenXR apps. |
| **[android-xr/android-xr-interaction-framework-unity-package](https://github.com/android-xr/android-xr-interaction-framework-unity-package)**<br>![stars](https://img.shields.io/github/stars/android-xr/android-xr-interaction-framework-unity-package?style=flat-square) ![release](https://img.shields.io/github/v/release/android-xr/android-xr-interaction-framework-unity-package?include_prereleases&style=flat-square&label=release) | Unity package for the Android XR Interaction Framework. |
| **[android-xr/android-xr-unreal-vendor-plugin](https://github.com/android-xr/android-xr-unreal-vendor-plugin)**<br>![stars](https://img.shields.io/github/stars/android-xr/android-xr-unreal-vendor-plugin?style=flat-square) ![release](https://img.shields.io/github/v/release/android-xr/android-xr-unreal-vendor-plugin?include_prereleases&style=flat-square&label=release) | Android XR plugins for Unreal Engine 5.6 and 5.8. |
| **[android-xr/experiments](https://github.com/android-xr/experiments)**<br>![stars](https://img.shields.io/github/stars/android-xr/experiments?style=flat-square) | Android XR SDK demos built with Compose for XR, ARCore and spatial audio. |
| **[android/android-xr-unity-package](https://github.com/android/android-xr-unity-package)**<br>![stars](https://img.shields.io/github/stars/android/android-xr-unity-package?style=flat-square) ![release](https://img.shields.io/github/v/release/android/android-xr-unity-package?include_prereleases&style=flat-square&label=release) | Android XR Extensions for Unity: object, marker and QR tracking, scene meshing, anchors. |
| **[android/xr-codelabs](https://github.com/android/xr-codelabs)**<br>![stars](https://img.shields.io/github/stars/android/xr-codelabs?style=flat-square) | Projects for the Android XR codelabs: spatial panels, orbiters, environments. |
| **[android/xr-samples](https://github.com/android/xr-samples)**<br>![stars](https://img.shields.io/github/stars/android/xr-samples?style=flat-square) | Jetpack XR SDK sample apps for Android XR headsets and glasses. |
| **[android/xr-unity-samples](https://github.com/android/xr-unity-samples)**<br>![stars](https://img.shields.io/github/stars/android/xr-unity-samples?style=flat-square) ![release](https://img.shields.io/github/v/release/android/xr-unity-samples?include_prereleases&style=flat-square&label=release) | Unity sample scenes for Android XR: passthrough, hand, eye and face tracking. |
| **[google-ar/jetpack-xr-natives](https://github.com/google-ar/jetpack-xr-natives)**<br>![stars](https://img.shields.io/github/stars/google-ar/jetpack-xr-natives?style=flat-square) ![release](https://img.shields.io/github/v/release/google-ar/jetpack-xr-natives?include_prereleases&style=flat-square&label=release) | Native libraries behind the Jetpack XR SDK, including its OpenXR runtime. |

---

## Suggest a repo

**Fastest:** use the **Suggest a repo** button on the [site](https://angeldark92.github.io/GalaxyXR-Forge/#suggest-a-repo) — paste the link, pick a group. CI prepares the card and a pull request; nothing is added until a maintainer reviews and merges it.

Or run it locally, one command:

```sh
python tools/add-repo.py https://github.com/owner/name --group apps-samples
```

The tool refuses private or already-listed repos, reads the license and latest release, writes the entry with today's `added` date, appends a changelog entry, regenerates every generated file and runs both link checks. `--dry-run` prints the entry without writing anything.

Manual edits still work: add a file under `catalog.d/<group>/` and one under `changelog.d/`, run `python tools/build.py`, then `python tools/check-links.py` and `python tools/check-repos.py`. One file per repo is why two pending additions never conflict.

CI gates every pull request on all four checks, so a PR with stale or hand-edited generated files cannot merge. See [`.agents/skills/`](.agents/skills/) for the full procedure.

## For agents

This repo is agent-ready. Start with [`AGENTS.md`](AGENTS.md); [`catalog.json`](catalog.json) is the machine-readable index; [`.agents/skills/`](.agents/skills/) maps every Galaxy XR repo and its local checkout.

## Changelog

- `2026-12-20` — gxr-pogo-pd-patch added
- `2026-12-15` — Added 20 Galaxy XR repositories
- `2026-12-15` — Added Official Android XR SDK & samples group and 9 repositories
- `2026-12-15` — gxr-root-modules records added
- `2026-12-14` — Removed a repository that no longer exists
- `2026-12-14` — galaxyxr-boundary-radius added

Full history: [`CHANGELOG.md`](CHANGELOG.md) · [site Changelog tab](https://angeldark92.github.io/GalaxyXR-Forge/#changelog).

## Notes

- Unofficial community hub — not affiliated with Samsung. Each catalogued project keeps its own license.
- Rooting and module installation carry risk; read the owning project's docs first.
- No game files, firmware dumps or proprietary binaries are distributed here.

<div align="center"><sub>Curated 2026-12-20 · 100 repos</sub></div>
