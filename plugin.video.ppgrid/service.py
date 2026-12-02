"""Two quiet jobs, for as long as Kodi runs:
- Six Degrees Custom's fixes go back into POV after it updates itself (pov_inject.py), within a few seconds and before
  anything can be played: an update replaces POV's router.py. Checking is one small file read.
- Home's collections are kept in step with Xperience (hub_live.py): at startup, every 3 hours, and when the link changes.
"""
import time

import xbmc

import hub
import hub_live
import pov_inject

EVERY = 3 * 3600


class Monitor(xbmc.Monitor):
    changed = False

    def onSettingsChanged(self):
        self.changed = True


monitor, checks, synced, link = Monitor(), 0, 0.0, hub.xp_link()
try:
    hub_live.start()
except Exception as e:
    xbmc.log(f"Grid helper: live collections ({e})", xbmc.LOGWARNING)
while True:
    try:
        for done in pov_inject.patch():
            xbmc.log(f"Grid helper: POV {done}", xbmc.LOGINFO)
    except Exception as e:
        xbmc.log(f"Grid helper: POV's fixes not loaded ({e})", xbmc.LOGWARNING)
    checks += 1
    if monitor.changed:                 # another link was pasted: Home follows it at once
        monitor.changed = False
        try:
            if hub.xp_link() != link:
                link = hub.xp_link()
                hub.xp_check()
                xbmc.log(f"Grid helper: Xperience: {hub_live.sync()}", xbmc.LOGINFO)
                synced = time.time()
        except Exception as e:
            xbmc.log(f"Grid helper: new link not read ({type(e).__name__})", xbmc.LOGWARNING)
    # the first look once Home has loaded its lines; none while something plays
    if checks > 15 and time.time() - synced > EVERY and not xbmc.getCondVisibility("Player.HasVideo"):
        synced = time.time()
        try:
            xbmc.log(f"Grid helper: Xperience: {hub_live.sync()}", xbmc.LOGINFO)
        except Exception as e:
            xbmc.log(f"Grid helper: Xperience not read ({type(e).__name__})", xbmc.LOGWARNING)
    try:
        hub_live.reload()
    except Exception as e:
        xbmc.log(f"Grid helper: skin not reloaded ({type(e).__name__})", xbmc.LOGWARNING)
    if monitor.waitForAbort(2 if checks < 60 else 10):
        break
