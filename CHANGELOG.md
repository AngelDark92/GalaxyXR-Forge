# Changelog

Catalog changes, newest first. Generated from [`changelog.d/`](changelog.d/) by `tools/build.py` — never edit this file by hand.

## 2027-01-01 — DroidDeck removed

- Removed Droid-Deck/DroidDeck from Games & Emulation: the repository is unavailable (issue #49).

## 2026-12-20 — gxr-pogo-pd-patch added

- Added compdoge/gxr-pogo-pd-patch to Foundations & Upstreams (issue #46).

## 2026-12-15 — Added 20 Galaxy XR repositories

- Added lightofmysoul/samsung_kernel_galaxy_xr to Root & Kernel.
- Added lightofmysoul/galaxyxr-ubuntu-builder to Root & Kernel.
- Added lightofmysoul/galaxyxr-audio to Root & Kernel.
- Added aali195/gxr-root-modules to KernelSU Modules.
- Added compdoge/VRCFT-GalaxyXR-Root-FT to Face & Eye Tracking.
- Added 4uva4ek/xr-summary-overlay to PC VR & Streaming.
- Added 4uva4ek/galaxyxr-steamlink-patches to App Patches & Ports.
- Added SinonVT/GalaxyXR-VLC to App Patches & Ports.
- Added Droid-Deck/DroidDeck to Games & Emulation.
- Added lightofmysoul/galaxyxr-mini-tools to Tools & Diagnostics.
- Added ryush00/GXRAwake to Tools & Diagnostics.
- Added anthkeller/GalaxyXR-CameraProbe to Tools & Diagnostics.
- Added 4uva4ek/apk-uploader to Tools & Diagnostics.
- Added dongridong/Galaxy_for_teleoperation to Apps & Samples.
- Added Zinthorr/Zinthorrs-World to Apps & Samples.
- Added Jax-Danger/Godot-Samsung-XR to Apps & Samples.
- Added TakahiroMiyaura/AndroidXR-UnityTemplates to Apps & Samples.
- Added booinspace/galaxyxr-custom-home to Apps & Samples.
- Added MinJunKang/GalaxyXR-360 to Apps & Samples.
- Added GodotVR/godot_openxr_vendors to Foundations & Upstreams.

## 2026-12-15 — Added Official Android XR SDK & samples group and 9 repositories

- Added Official Android XR SDK & samples group for Google's Android XR SDKs, engine plugins and sample apps. Not Galaxy XR-specific, but they run on it.
- Added android/xr-samples to Official Android XR SDK & samples.
- Added android-xr/experiments to Official Android XR SDK & samples.
- Added android/xr-unity-samples to Official Android XR SDK & samples.
- Added android/xr-codelabs to Official Android XR SDK & samples.
- Added android/android-xr-unity-package to Official Android XR SDK & samples.
- Added android-xr/android-xr-unreal-vendor-plugin to Official Android XR SDK & samples.
- Added android-xr/android-xr-interaction-framework-core to Official Android XR SDK & samples.
- Added android-xr/android-xr-interaction-framework-unity-package to Official Android XR SDK & samples.
- Added google-ar/jetpack-xr-natives to Official Android XR SDK & samples.

## 2026-12-15 — gxr-root-modules records added

- Added KernelSU module records for aali195/gxr-root-modules, both tested on firmware AZF3 per their module READMEs.

## 2026-12-14 — Removed a repository that no longer exists

- Removed stearnsbq/questlhsync-galaxy-xr (KernelSU modules) and its module record: the repository returns 404 on GitHub. CreoleVR/QuestLHSync stays listed.

## 2026-12-14 — galaxyxr-boundary-radius added

- Added zeee2/galaxyxr-boundary-radius to root-kernel.

## 2026-12-12 — Removed two repositories that no longer exist

- Removed Tony-Klink/GabbleXR-server (Face & eye tracking): the repository returns 404 on GitHub.
- Removed ngocthanhgl/morphe-audit-bot (Tools): the repository returns 404 on GitHub.

## 2026-12-12 — morphe-youtube-xr-patches added

- Added rikukunms2/morphe-youtube-xr-patches to app-patches.

## 2026-11-21 — GXR Tools catalog refresh and a source-only AZJ2 SystemUI port

- Renamed aali195/gxr-profiler to aali195/gxr-tools and updated its Tools description for GXR Profiler telemetry and GXR Manager diagnostics, apps, files and settings, with release v2.1.0.
- Refreshed 4uva4ek/galaxyxr-modules around Controller Suite whitening and timestamp fixes, haptics, OpenXR QUALITY, OTA control and SystemUI optimization instead of deprecated standalone modules.
- Added gxr_systemui_optimization_azj2 to booinspace/galaxyxr-modules: a source-only experimental AZJ2 port of 4uva4ek SystemUI Optimization v0.4.0, outside the 2026.11.15 release.

## 2026-11-15 — Owner-reported AZF3 coverage for the 32 untargeted module records

- Recorded the owner's statement that every module record previously carrying no firmware target was tested on I610UEU2AZF3, and labelled those 32 records AZF3: 4uva4ek/galaxyxr-modules (18), BlueScorpioVR/galaxyxr-modules (5), BreadDoesStuff/galaxy-xr-modules (5), compdoge/gxr-ksu-modules (2), compdoge/gxr-root-ft (1) and stearnsbq/questlhsync-galaxy-xr (1).
- The source is the owner's firmware-test confirmation of 2026-11-15, not independent device testing by this catalog, and no upstream release note is cited for these targets. Each reclassified record carries the note `Owner reports tested on I610UEU2AZF3.` and links this entry as its source.
- The 12 booinspace/galaxyxr-modules AZJ2 records and 4uva4ek Framebuffer10 0.5.1 (AZF3) keep their targets, sources and notes unchanged. Module statuses and comparison families are unchanged; the records now split 12 AZJ2 and 33 AZF3.
- Corrected the BlueScorpioVR/galaxyxr-modules repository note, which claimed its window-curvature module had no stated firmware target.

## 2026-11-15 — booinspace AZJ2 modules refreshed to the 2026.11.15 release

- Replaced the booinspace/galaxyxr-modules list with the 12 modules in the azj2-modules-2026.11.15 release: Window Controls, Saved Workspaces, Wi-Fi ADB, Framebuffer10, mic gain boost, MV-HEVC eye fix, no low-light toast, OpenXR QUALITY, passthrough anywhere, QuestLHSync, root face tracking and wear-aware blanking.
- Removed the obsolete standalone Borderless, Rotation and curvature recovery records; the combined Window Controls package replaces them, and Saved Workspaces requires Window Controls 0.1.70+.
- Added AZJ2 target firmware with source links, cross-repo family keys, and the AZF3-only note for 4uva4ek Framebuffer10 0.5.1.

## 2026-11-13 — Five more AZJ2 modules and a module-tab audit

- Added Framebuffer10, MV-HEVC eye fix, QuestLHSync, root face tracking and wear-aware dimming to the booinspace/galaxyxr-modules records.
- Added gxr-handtracking-toggle from compdoge/gxr-ksu-modules.
- Re-audited all seven module-publishing repos: BlueScorpioVR, BreadDoesStuff, compdoge/gxr-root-ft and stearnsbq are unchanged upstream.
- 4uva4ek retired ten standalone modules from its module registry; the deprecated and internal entries stay listed for history.

## 2026-11-12 — GXR-Distortion-Profile added

- Added AngelDark92/GXR-Distortion-Profile to Root & Kernel (issue #28).

## 2026-11-12 — galaxyxr-root added

- Added booinspace/galaxyxr-root to Root & Kernel (issue #27).

## 2026-11-12 — galaxyxr-modules added

- Added booinspace/galaxyxr-modules to KernelSU Modules (issue #26).

## 2026-11-12 — booinspace galaxyxr-modules records added

- Added KernelSU module records for booinspace/galaxyxr-modules.

## 2026-11-06 — power-moon-vr added

- Added evertec82/power-moon-vr to Games & Emulation (issue #24).

## 2026-10-29 — Suggest a repo moves into the Catalog tab

- Moved the Suggest a repo button from the hero into the Catalog header, mirroring Post news on the News tab; Star on GitHub stays in the hero.

## 2026-10-29 — News tab and a rebuilt site navigation

- Added a News tab backed by news.d/ — one file per post — with a Post news form, an add-news workflow that opens a pull request, and tools/add-news.py for local posts.
- Moved Star on GitHub and Suggest a repo out of the navigation into the hero; the views are now a real tab bar, and the catalog Filters button lives in the catalog toolbar beside the search box.

## 2026-10-29 — News archive loads on demand

- The News tab now ships the six newest posts in the page and fetches the rest from docs/news.json only when someone asks for them, so the catalog page no longer grows with the news archive. Deep links load the post they point at, and the newest page still works without JavaScript.

## 2026-10-29 — gxr-profiler added

- Added aali195/gxr-profiler to Tools & Diagnostics (issue #20).

## 2026-10-28 — LinkFT added

- Added compdoge/LinkFT to Face & Eye Tracking (issue #18).

## 2026-10-26 — Kernel modules tab

- Added a Kernel modules tab listing 32 KernelSU modules from 6 repositories, grouped by repo and including compdoge/gxr-root-ft outside the KernelSU Modules group.
- Added module-level metadata under modules.d/, one file per module-publishing repository.

## 2026-10-25 — WYGxrControllerFix added

- Added wooyounsoft/WYGxrControllerFix to PC VR & Streaming (issue #14).

## 2026-10-23 — Duplicate stearnsbq/QuestLHSync entry removed

- Removed stearnsbq/QuestLHSync from Foundations & Upstreams; its Galaxy XR work is already covered by stearnsbq/questlhsync-galaxy-xr in KernelSU Modules and by CreoleVR/QuestLHSync upstream.

## 2026-10-23 — OFXR Bridge family added

- Added tig3rmast3r/OFXR-Bridge, the original optical-flow frame-generation OpenXR layer, to PC VR & Streaming.
- Added djules75/OFXR-Bridge, its 2X/3X and DLSS Hybrid fork, to PC VR & Streaming.
- Added elliotttate/OFXR-Bridge, its native DLSS-G build line, to PC VR & Streaming.
- Added ReverVR/OFXR-Bridge-Rever, an independent binding-queue fork, to PC VR & Streaming.

## 2026-10-22 — steamvr-addon-manager added

- Added aali195/steamvr-addon-manager to Tools & Diagnostics (issue #11).

## 2026-10-22 — gxr-ghostlock added

- Added compdoge/gxr-ghostlock to Root & Kernel.

## 2026-10-22 — CreoleVR QuestLHSync added

- Added CreoleVR/QuestLHSync to Foundations & Upstreams.
- Described stearnsbq/QuestLHSync as the fork to be used with the CreoleVR project.

## 2026-10-21 — steamlink-androidxr-patched added

- Added AngelDark92/steamlink-androidxr-patched to PC VR & Streaming (issue #8).

## 2026-10-19 — Star link on the site and in the README

- Added a **Star on GitHub** link to the site header and footer, and a stars badge plus link at the top of the README.

## 2026-10-19 — ScreenStreamerXR added

- Added BlueScorpioVR/ScreenStreamerXR to Apps & Samples (issue #1).

## 2026-10-19 — PRs rebase themselves; merge needs a green catalog status

- `rebase-open-prs.yml` runs on every push to `main` (and on demand): each open in-repo PR is rebased; a conflict is rebuilt by `repair-add-pr.py` — entry and original `added` date kept, main's generated files taken — then `validate.yml` is dispatched for the new head.
- `main` now requires the `catalog` status before a PR can merge. `validate.yml` publishes it as a commit status, because a check run from a dispatched workflow is not attached to the pull request.
- Fork PRs are skipped by the rebase workflow: it cannot push to another owner's branch. Use the Add repo issue flow for outside contributions.

## 2026-10-19 — One file per repo: catalog.d and changelog.d

- Catalog entries now live one file each (`catalog.d/<group>/<owner>__<name>.json`) and changelog entries one file each (`changelog.d/`). Two pending additions touch different files, so they cannot conflict — fork PRs included. `changelog.json` is gone.
- `build.py` merges both directories, checks that each file name matches its entry, and derives the newest date. `add-repo.py`, `check-links.py`, `check-repos.py` and `repair-add-pr.py` all read through it.
- Card and changelog order are deterministic: entries by file name within a group, changelog newest date first.

## 2026-10-19 — One-command add and a zero-backend contribution path

- `tools/add-repo.py` adds a repo in one command: it refuses private, archived or already-listed repos, reads license, latest release and topics, writes the entry with today's date, appends the changelog entry, rebuilds every generated file and runs both link checks.
- The site now has an **Add repo** button: paste the link, pick a group, and it opens a prefilled GitHub issue. `add-repo.yml` turns that issue into a branch and a pull request through the same tool; it never trusts the issue for anything but the URL and the group.
- `validate.yml` gates every pull request: catalog and changelog validation, a stale-generated-file diff, `check-links.py` and `check-repos.py`. A PR with hand-edited or stale `README.md`, `CHANGELOG.md` or `docs/index.html` cannot merge.
- `tools/issue-payload.py` parses the issue body; `.github/ISSUE_TEMPLATE/add-repo.md` is the manual form of the same three fields.

## 2026-10-19 — Button renamed to Suggest a repo

- The site button and dialog, the issue template and the README section now say **Suggest a repo** — nothing is added until a maintainer reviews and merges the pull request.
- The dialog opens on `#suggest-a-repo`; the old `#add-repo` hash still works.

## 2026-10-19 — Bachata-S4 added

- Added JICA98/Bachata-S4 to Foundations & Upstreams (issue #2).

## 2026-10-19 — Add-PR conflicts repaired, entry dates preserved

- `catalog.json` no longer stores `updated`: `build.py` derives the newest date from entries and the changelog, so two pending adds no longer edit the same line.
- `tools/repair-add-pr.py` rebuilds a conflicted add-PR on main: it keeps this branch's entry and its **original** `added` date, takes main's generated files, rebuilds and commits. A rebase never re-dates an entry.
- `tools/add-repo.py` refuses to run while `catalog.json` or `changelog.json` has uncommitted edits, so a pending add in the same checkout cannot ride into the next entry (`--force` overrides).

## 2026-10-17 — Orange cursor glow

- The site now carries a soft orange glow that eases toward the pointer: one fixed radial-gradient layer moved with a composited transform in a single requestAnimationFrame loop.
- The glow is skipped on touch devices and for reduced-motion visitors, and its loop stops when the pointer settles or the tab is hidden.

## 2026-10-17 — Filters rail moves out to the left on wide screens

- Site layout: from 1840px up the filter rail leaves the centered column and sits to its left with a fixed 26px gap — closer to the window edge, but never flush against it.
- The width the rail frees goes to the repository grid, which shows three cards per row there; narrower screens keep the previous layout.

## 2026-10-17 — Filters move into a left side rail

- Site layout: search, group and status filters now sit in a rail on the left of the catalog — sticky on desktop and collapsed or expanded with the Filters button.
- On narrow screens the rail becomes an off-canvas drawer with a backdrop, closed by the X, the backdrop, Escape or the Show-N button; the Changelog tab hides the rail.
- The rail shows live counts per group and per status chip; the desktop show / hide choice is remembered in the browser.

## 2026-10-17 — Filters menu opens as a glass dropdown

- The filter panel is frosted glass now: translucent gradient, blur and saturation backdrop filter, hairline border and a deep shadow, with an opaque fallback on browsers without backdrop-filter.
- Opening and closing is pure CSS — fade, drop and a slight scale from the top-left corner, sliding in the same panel on phones — and the panel closes on Escape or a click outside it, like a dropdown.

## 2026-10-17 — Filter figures now count what each filter would show

- Every number in the filters panel is computed from the current selection: group counts follow the search box and the active status filters, status counts also follow the chosen group, and each status chip counts the repositories it would leave on screen.
- Fixed: collapsing the panel wrapped the repo grid into a second grid row and pushed the whole catalog down the page — the collapsed track now shrinks to zero instead of dropping out of the grid.
- Fixed: on desktop the panel no longer closes when a card is clicked; the Filters button and Escape close it, and the phone drawer keeps its backdrop click.

## 2026-10-17 — AstroQuest removed; badge errors no longer print

- Removed evertec82/AstroQuest from Games & Emulation: the repository is gone now (GitHub answers 404), so its card linked nowhere.
- Site cards no longer print an error word as a figure: when shields.io answers "invalid" or another error string, that badge is hidden rather than showing the word, the string is never cached, and the value is retried once the cache expires.
- A release pill now only appears for repositories the catalog gives a single release stream, so the live lookup can no longer add one to a card built without a release badge.

## 2026-10-17 — AstroQuest back in the catalog

- Restored evertec82/AstroQuest to Games & Emulation. It had answered 404 from three independent checks — the GitHub API, shields.io and a signed-in browser — and was removed; it answers again, so the card is back.
- Its release badge now reads v0.8.6 (Game 1.04 soccer timing fix, 2026-10-14). Every other catalogued repo was re-checked the same way: 54 of 54 are present, none renamed, transferred, archived or gone.

## 2026-10-16 — Stars and releases load live on the site cards

- Site cards now fetch each repo's star count and latest release in the visitor's browser (shields.io JSON, cached 30 minutes, refreshed in the background), so both stay current with no catalog edits or rebuilds.
- Release badges include prereleases now, so beta-only repos no longer show a red "no releases or repo not found" badge.

## 2026-10-16 — Input Forwarder for Apollo streaming

- Added BlueScorpioVR/androidInputForwarder to PC VR & Streaming: a root-only app that forwards a Bluetooth controller, keyboard and mouse to an Apollo PC while another app owns the screen.

## 2026-10-16 — ALVR face-tracking module, and a badge bump

- Added compdoge/VRCFT-ALVR-UE to Face & Eye Tracking: the PC-side VRCFaceTracking receiver that pairs with gxr-root-ft.
- compdoge/gxr-root-ft release badge brought up to v1.3.8.

## 2026-10-14 — VectorXR

- Added DienerTech/vectorxr to PC VR & Streaming.

## 2026-10-14 — Obtainium and the emulation pack

- Added ImranR98/Obtainium to Tools & Diagnostics.
- Added RJNY/Obtainium-Emulation-Pack to Games & Emulation.

## 2026-10-14 — NEW badges for freshly added repos

- Every catalog entry now records the date it was added.
- The site marks entries from the last 5 days with a NEW badge and a New filter, computed in the visitor's browser so they expire on their own.

## 2026-10-14 — NEW badge tuned to real additions

- The badge now starts from the catalog's new_badge_since baseline, so the initial bulk seeding is not flagged as new.
- Only entries added on or after 2026-10-14, within the last 5 days, carry NEW.

## 2026-10-14 — NEW badge and New filter brought back into sync

- Fixed: the badge's own CSS overrode the hidden attribute, so every card wore NEW while the filter matched only the window set.
- The 5-day window is now the only rule — no baseline — and the badge, the chip count and the New filter share one predicate.

## 2026-10-14 — KernelSU module source, and a renamed relay repo

- Added compdoge/gxr-ksu-modules to KernelSU Modules: a module source the GXR manager browses under Sources.
- compdoge/gxr-alvr-ft follows its rename to compdoge/gxr-root-ft, with its release badge brought up to date.

## 2026-10-14 — Aurora Store and a changelog tab

- Added whyorean/AuroraStore to Tools & Diagnostics.
- The site gained a Changelog tab, rendered from this file like everything else; CHANGELOG.md mirrors it for GitHub.

## 2026-10-13 — PimaxMagic4All, PCVR Mods Hub and Moonlight XR

- Added mbucchia/PimaxMagic4All, Mr-Nlce/PCVR-Mods-Installer-Hub and Gilleece/moonlight-android-xr to PC VR & Streaming.
- Widened that group's blurb to cover PC-side VR tooling.

## 2026-10-13 — Game Link and QuestLHSync entries enriched

- 4uva4ek/galaxy-xr-game-link line corrected after reading its README.
- stearnsbq/questlhsync-galaxy-xr gained its v0.4.1 release badge and a PC-side requirement note.

## 2026-10-13 — diabl0w/KernelSU moved to Foundations

- Moved diabl0w/KernelSU out of Root & Kernel: it is the source base both root stacks build on, not an XR deliverable.

## 2026-10-13 — Catalog opens with 25 repos

- Added the first 25 repos across 8 groups: root and kernel tooling, KernelSU modules, PC VR drivers, app patches, emulation and diagnostics.
- README, Pages site and agent docs published, all generated from catalog.json.

## 2026-10-13 — ALVR USB badge and pyrowave note

- Terminal-ennui/Galaxy_XR_ALVR_USB gained its v0.2.0-beta release badge and a sharper line.
- Terminal-ennui/pyrowave is now marked as the codec fork behind the ALVR 4:4:4 builds.

## 2026-10-13 — 20 more repos and a new Apps & Samples group

- Added 20 community repos found by a GitHub sweep: Lighthouse sync modules, ALVR streaming variants, face-tracking relays, lens QR tools and more.
- New Apps & Samples group for players, samples and small apps.
