# Nocturne Custom & Passe-partout Custom

A personal Kodi skin for CoreELEC (Kodi 22), forked from
[Nocturne](https://github.com/KarmaMole/kodi-skins) v0.9.19 by KarmaMole.
Licensed under GPL-2.0-or-later, same as the original (see `skin.nocturne.custom/LICENSE.txt`).

## Passe-partout Custom

`skin.passepartout.custom/` is Passe-partout 0.9.22 by KarmaMole with POV in place of the Kodi library: Home's
exhibition / Continue watching / the rest of the room, the Films and Series words (POV menus) and Search all come
from POV; Music is hidden. OK opens Kodi's info page, its Play runs POV, Back stops playback (same pieces as below).

## Six Degrees Custom

`skin.sixdegrees.custom/` is Six Degrees 0.9.22 by KarmaMole with POV in place of the Kodi library. The map's four
lines come from TMDb through the grid helper (`plugin.video.ppgrid`, modes `sd_station` / `sd_line`): Up the
director's films, Right the lead actor's, Left the second star's, Down the same year and genre - most popular
first, loaded one line at a time (Kodi 22 RC crashes when several add-on Pythons start together). Home has three
tabs: Home, Movies (where Kodi starts) and Series. The Home tab shows your collections from a Nuvio / Xperience
export (`tools/make_sd_hub.py`, data in `tools/data/`): each collection is a line of folder tiles, and a folder opens
the grid with its catalogs as tabs. A streaming service's folder shows that service's logo at the top: the grid helper
fetches it from TMDb once and keeps a day and a night version on the box (`addon_data/plugin.video.ppgrid/logos`,
never in the repo), with any part too dark or too pale for the theme recoloured; where that can't be made (Kodi without
Pillow, e.g. on Android) or TMDb has none (Shudder), Xperience's white logo tinted to the theme; else the folder's
name. With your own Xperience link
(Skin settings → Xperience link), everything below Continue Watching follows your Xperience layout - rows, folders, tab
order and covers - and is checked at startup and every 3 hours (`plugin.video.ppgrid/hub_live.py`); the link stays on
the box. Without one, Home shows the collections it ships with, the TMDb / Trakt ones only
(`plugin.video.ppgrid/hub_rules.py`). While something plays, the player's icons open the season's episodes or the other
copies, and a new copy carries on from the same point (`tools/make_sd_player.py`, `plugin.video.ppgrid/sd_player.py`). Movies and Series thread every POV list
on a vertical spine (`tools/make_sd_home.py`), each line its own list, loaded the first time you reach it and kept:
Up / Down change lines (instantly once loaded; each line keeps its place), Left / Right browse, OK boards the map,
Play/Pause or Info opens the station page, and resting 5 s on a title previews its four lines. Series board a
series map (Up: the creator). Index lists POV's film lists, each opening a 2 x 10 grid. Search
(`tools/make_sd_search.py`) looks for films and series at once, a row each, every title with its year, sorted by best
match, newest, most popular or highest rated; OK opens the station page. The
station page's Play runs POV and turns into the loading view, then POV's source picker in the skin's look
(`tools/make_sd_sources.py`); on a series, Open goes to the series page (`tools/make_sd_series.py`, data from
`plugin.video.ppgrid/series.py`): the show's backdrop washed into its own colour, one button to resume / start the
next episode, season posters (more than one season), the season's episodes, then cast and details. Night mode: Skin settings, first row
(`tools/night_colors.py skin.sixdegrees.custom`). Music is hidden. Shapes are drawn for the 4K GUI by
`tools/make_sd_4k.py` (run it after the other generators; needs Pillow and numpy). Kodi draws a bordered texture's
corners at one texel per skin unit (half the 4K screen's density), so the pass redraws every fixed-size shape at its
own size, lays out text-width buttons at 2x and shrinks them 50%, keeps one set of arrow badges, and ends with a list
of any rounded shape still drawn soft - new UI should leave that list empty. The OSD's Player stats page
(`tools/make_sd_stats.py`) shows live numbers that `scripts/stats.py` reads from the box while it is open: the
decoder's bitrate over the last minute, frames and drops, the HDMI output and what the TV supports, Wi-Fi and the
system. Home's Continue Watching line (`hub.continue_items`) is your Trakt playback progress - films and episodes
stopped part-way, which drop off once watched (80 %) - and Next Up: the next unwatched episode of each show watched in
the last 60 days (Trakt's progress; shows hidden from progress on Trakt are left out). POV's Up Next pop-up is a card in
the bottom-right corner (`1080i/episodes.xml`): the next episode's still and name; Play now goes on to it, Stop (or the
remote's Stop) ends the episode and goes to Home, Back hides the card and lets the episode end with nothing after it;
an ignored countdown goes on to the next episode. `tools/make_sd_4k.py` also applies two rules to every screen:
masked posters and backdrops are drawn "stretch" (Kodi crops a mask along with a "scale" image, squaring the corners
of an odd-shaped file), and the add-on lists keep their order without reloading on play / stop, with an empty folder
when their source is empty (instead of the root folder).

Six Degrees Custom's fixes to POV live in the grid helper, `plugin.video.ppgrid/sd_pov_hooks.py`, and wrap POV's
functions by name while it runs rather than editing its code: Back on Resume / Start over returns to the copies list on
the chosen copy; Up Next ignores a credits time of 0 (the credits databases' "no data") or one in the first half of the
episode, so it no longer opens at the start; stopping an episode yourself drops the queued next one (it played in a
loop); and the Up Next card gets the next episode's still. POV loads them through one import line at the top of its
`resources/lib/router.py`, which `pov_inject.py` adds; a POV update replaces that file, so the grid helper checks for
the line on every call (before any play) and `deploy.sh` runs it too. If a POV update renames something a fix wraps,
that fix turns off and says so in the log ("POV hook"); POV runs as it is.

## Layout

- `skin.nocturne.custom/` – the skin add-on itself (installed to `/storage/.kodi/addons/` on the box)
  - `colors/defaults.xml` – color palette
  - `1080i/` – window and include XML
  - `media/` – textures
- `tools/make_pov_rows.py` – generates `1080i/Includes_PovRows.xml`, the POV sections on the Films tab
  (layout rules, lists and seeds are at the top of the script)
- `skin.nocturne.custom/keymaps/nocturne_ok.xml` – OK opens Kodi's info page in video lists; Back stops playback
  (the skin installs it itself via `Timers.xml` → `scripts/install_keymap.py`)
- `repository.nocturne.custom/` – the Kodi repository add-on; `tools/build_repo.py` + `.github/workflows/publish.yml`
  publish it with the skin to GitHub Pages on every push to `main`
- `deploy.sh` – syncs the skin and keymaps to the box over SSH and reloads them

## Deploy

```sh
echo <your box's address> > local/kodi_host   # once; git ignores it
./deploy.sh
KODI_HOST=<another box> ./deploy.sh
```

Requires SSH key login as `root` on the CoreELEC box.

## Install on Kodi (for anyone)

Install through the Kodi repository, not from GitHub's "Code → Download ZIP" or a folder in this repo: the
`addon.xml` files here say `1.0.0`, and only the repository's zips carry the real, current version.

1. Kodi → Settings → System → Add-ons → turn on **Unknown sources**.
2. Settings → File manager → Add source → `https://animate98.github.io/kodi-nocturne-custom/` (name it e.g. `pp`).
3. Add-ons → Install from zip file → `pp` → `repository.nocturne.custom.zip`.
4. Add-ons → Install from repository → Nocturne Custom Repository → Look and feel → Skin →
   **Passe-partout Custom** (or Nocturne Custom). Kodi installs the grid helper and the other dependencies
   with it; POV (`plugin.video.pov`) must already be installed and set up.
5. Settings → Interface → Skin → Passe-partout Custom.

Every push to `main` publishes new versions (`1.0.<run number>`) of all add-ons; Kodi picks them up with its
normal add-on updates (or Add-ons → My add-ons → … → Check for updates).

**Stuck on an old build?** (e.g. a skin installed from a zip by hand): do steps 2–4 above; installing from
the repository replaces it with the current version, and from then on it updates itself.
