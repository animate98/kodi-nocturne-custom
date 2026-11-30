# Keeps the skin's keymaps installed: an add-on from a repository can't place files in userdata/keymaps, so
# Timers.xml runs this once per Kodi session (after a while idle: Kodi 22 RC's Python crashes when several scripts
# start together). Copies keymaps/*.xml to the profile when they differ, then reloads the keymaps.
import xbmc
import xbmcvfs

SRC = "special://skin/keymaps/"
DST = "special://profile/keymaps/"

# another skin's keymaps (Passe-partout Custom's OK router opens its window 1160, which here is the map): only the
# active skin's stay; that skin's own installer puts them back when it is active again
OTHERS = ("nocturne_ok.xml",)

changed = False
for name in OTHERS:
    if xbmcvfs.exists(DST + name):
        xbmcvfs.delete(DST + name)
        changed = True
        xbmc.log(f"Six Degrees Custom: removed another skin's keymap {name}", xbmc.LOGINFO)
_, files = xbmcvfs.listdir(SRC)
if not xbmcvfs.exists(DST):
    xbmcvfs.mkdirs(DST)
for name in files:
    if not name.endswith(".xml"):
        continue
    with xbmcvfs.File(SRC + name) as f:
        new = f.read()
    old = ""
    if xbmcvfs.exists(DST + name):
        with xbmcvfs.File(DST + name) as f:
            old = f.read()
    if new != old:
        with xbmcvfs.File(DST + name, "w") as f:
            f.write(new)
        changed = True
        xbmc.log(f"Six Degrees Custom: installed keymap {name}", xbmc.LOGINFO)
if changed:
    xbmc.executebuiltin("Action(reloadkeymaps)")

# Back on POV's Resume question returns to the copies list (scripts/pov_patch.py)
try:
    import sys
    sys.path.insert(0, xbmcvfs.translatePath("special://skin/scripts/"))
    import pov_patch
    for rel in pov_patch.patch():
        xbmc.log(f"Six Degrees Custom: POV {rel} updated (Back on Resume returns to the copies list)", xbmc.LOGINFO)
except Exception as e:
    xbmc.log(f"Six Degrees Custom: POV edit skipped ({e})", xbmc.LOGWARNING)
