"""Six Degrees Custom's player panels: the season's episodes, and the other copies (a switch that stays in the player).

Runs inside POV's own Python while POV plays (sd_pov_hooks.py: run() starts a Watch; Kodi 22 RC doesn't like a second
add-on Python next to it). The OSD's buttons (1080i/VideoOSD.xml) set Window(Home) sd.osd.cmd = episodes | sources; the
Watch opens the panel (1080i/sd_episodes.xml, sd_sources.xml; tools/make_sd_player.py). Window(Home) sd.osd.episodes /
sd.osd.sources say which buttons to show.

Episodes: OK on one queues it in POV (Sources.nextep_params), stops this one (POV saves the place) and POV goes on to
its copies. Sources: OK on a copy prepares it while this one keeps playing, then plays it from the same second in the
same player; POV's loop is held meanwhile (state["swap"]), so it doesn't take the change for a stop. A copy that can't
be prepared leaves this one playing; one that doesn't start gives way to the old one again.
"""
import threading

import xbmc
import xbmcgui

HOME = xbmcgui.Window(10000)
START_WAIT = 30      # seconds a new copy has to start playing


def log(msg, level=xbmc.LOGINFO):
    xbmc.log(f"Six Degrees Custom: player: {msg}", level)


def clear():
    for p in ("sd.osd.cmd", "sd.osd.panel", "sd.osd.episodes", "sd.osd.sources"):
        HOME.clearProperty(p)


class Watch(threading.Thread):
    """waits for the OSD's buttons while one playback runs"""
    def __init__(self, player, state, link, filename):
        threading.Thread.__init__(self, daemon=True)
        self.player, self.state, self.link, self.done = player, state, link, False
        self.results = [r for r in state.get("results") or [] if isinstance(r, dict)]
        self.current = playing_item(self.results, state.get("resolved"), filename)

    def run(self):
        clear()
        monitor, shown = xbmc.Monitor(), False
        try:
            while not self.done and not monitor.abortRequested():
                if not shown and getattr(self.player, "playback_event", None) is True:
                    shown = True
                    if getattr(self.player, "mediatype", "") == "episode":
                        HOME.setProperty("sd.osd.episodes", "1")
                    if len(self.copies()) > 1:
                        HOME.setProperty("sd.osd.sources", str(len(self.copies())))
                cmd = HOME.getProperty("sd.osd.cmd")
                if cmd:
                    HOME.clearProperty("sd.osd.cmd")
                    try:
                        {"episodes": self.episodes, "sources": self.sources}[cmd]()
                    except Exception as e:
                        log(f"{cmd} failed ({e})", xbmc.LOGWARNING)
                        self.state["swap"] = False
                    finally:
                        HOME.clearProperty("sd.osd.cmd")        # pressed again while it opened
                        HOME.clearProperty("sd.osd.panel")
                monitor.waitForAbort(0.15)
        finally:
            clear()

    # --- episodes ---------------------------------------------------------------------------------------------
    def episodes(self):
        from indexers.metadata import season_episodes_meta, tvshow_meta
        from modules import settings
        from modules.utils import get_datetime
        meta, user = self.player.meta, settings.metadata_user_info()
        season, episode = int(meta["season"]), int(meta["episode"])
        show = tvshow_meta("tmdb_id", meta["tmdb_id"], user, get_datetime()) or meta
        eps = season_episodes_meta(season, show, user) or []
        watched = watched_set(meta["tmdb_id"], season)
        today, items, at = get_datetime().isoformat()[:10], [], 0
        for e in eps:
            aired = str(e.get("premiered") or "")[:10]
            if not aired or aired > today:
                continue
            n = int(e.get("episode") or 0)
            li = xbmcgui.ListItem(e.get("title") or "", offscreen=True)
            li.setArt({"thumb": e.get("thumb") or ""})
            mins = int(e.get("duration") or 0) // 60
            li.setProperties({"facts": f"E{n}" + (f"  ·  {mins} min" if mins else ""), "episode": str(n),
                              "now": "1" if n == episode else "", "watched": "1" if n in watched and n != episode else ""})
            if n == episode:
                at = len(items)
            items.append(li)
        if not items:
            return
        panel = open_panel("sd_episodes.xml", items, at, {"sd.title": f"Season {season}", "sd.count": str(len(items))})
        show_panel(panel)
        pick = panel.picked
        del panel
        if pick is None or self.done:
            return
        n = int(items[pick].getProperty("episode"))
        if n == episode:
            return
        self.play_episode(meta, season, n, items[pick])

    def play_episode(self, meta, season, n, item):
        from modules.sources import Sources
        xbmc.executebuiltin("Dialog.Close(videoosd,true)")
        params = {"mode": "play_media", "mediatype": "episode", "tmdb_id": meta["tmdb_id"], "season": str(season),
                  "episode": str(n)}
        # the picked one, and nothing POV had lined up after this one
        self.state.update(nextep_play=True, picked=params)
        Sources.nextep_params.clear()
        Sources.nextep_params.insert(0, params)
        # the skin's hand-off cover while this one closes and the copies are looked for
        HOME.setProperty("sd.cw.title", meta.get("title") or "")
        HOME.setProperty("sd.cw.poster", meta.get("poster") or "")
        HOME.setProperty("sd.cw.facts", f"S{season} E{n}  ·  {item.getLabel()}")
        HOME.clearProperty("sd.pov.back")
        HOME.setProperty("sd.playcover", "1")
        self.player.stop()

    # --- sources ----------------------------------------------------------------------------------------------
    def copies(self):
        return [r for r in self.results if "Uncached" not in (r.get("cache_provider") or "")]

    def sources(self):
        items, at = [], 0
        copies = self.copies()
        for r in copies:
            name = (r.get("display_name") or r.get("name") or "").replace(".", " ").strip()
            li = xbmcgui.ListItem(name, offscreen=True)
            where = r.get("debrid") or (r.get("source") if r.get("scrape_provider") != "external" else "") or ""
            extra = strip_tags(r.get("extraInfo") or "").strip(" |").replace(" | ", "  ·  ")
            li.setProperties({"quality": str(r.get("quality") or "SD"),
                              "facts": "  ·  ".join(x for x in (r.get("size_label") or "", str(where), extra) if x),
                              "now": "1" if r is self.current else ""})
            if r is self.current:
                at = len(items)
            items.append(li)
        if not items:
            return

        def choose(panel, pick):
            """prepare the copy with the panel up; True closes it"""
            item = copies[pick]
            if item is self.current:
                return True
            panel.say("Preparing this source…")
            link = self.resolve(item)
            if link and not answers(link):
                link = None
            if self.done or panel.closing:
                return True
            if not link:
                panel.say("Source failed. Pick another.")
                xbmcgui.Dialog().notification("Source failed", "Still playing the one you had", xbmcgui.NOTIFICATION_INFO, 4000)
                return False
            panel.link, panel.item = link, item
            return True
        panel = open_panel("sd_sources.xml", items, at, {"sd.title": "Sources", "sd.count": str(len(items))}, choose)
        show_panel(panel)
        link, item, closing = panel.link, panel.item, panel.closing
        del panel
        if link and not closing and not self.done:
            self.swap(link, item)

    def resolve(self, item):
        if "unrestricted_link" in item:
            return item["unrestricted_link"]
        from modules.debrid import Source
        try:
            return Source(item, self.player.meta).resolve_sources()
        except Exception as e:
            log(f"copy not resolved ({e})", xbmc.LOGWARNING)
            return None

    def swap(self, link, item):
        p, st = self.player, self.state
        try:
            at = p.getTime()
        except Exception:
            return
        old = self.link
        xbmc.executebuiltin("Dialog.Close(videoosd,true)")
        st["swap"] = True
        try:
            if self.begin(link, at):
                self.link, self.current = link, item
                p.meta["url"] = link
                p.subs_searched = False     # subtitles for the new copy
                log(f"switched copy at {int(at)} s")
            elif st.get("swap_user_stop"):
                log("stopped while switching copy")
            else:
                log("the new copy didn't start, back to the old one", xbmc.LOGWARNING)
                xbmcgui.Dialog().notification("Source failed", "Back to the one you were watching",
                                              xbmcgui.NOTIFICATION_INFO, 4000)
                self.begin(old, at)
        finally:
            st["swap"] = False

    def begin(self, link, at):
        """play link from second at in this player; True once it plays"""
        p, st = self.player, self.state
        st.update(av=False, swap_error=False)
        li = p.make_listitem()
        li.setContentLookup(False)
        li.setLabel(p.title)
        try:
            from indexers.metadata import art_infodict
            from modules.settings import metadata_user_info
            li.setArt(art_infodict(p.meta, p.art_provider, metadata_user_info()))
        except Exception:
            pass
        li.setPath(link)
        li.setProperty("StartOffset", str(max(0, at - 1)))
        p.play(link, li)
        monitor = xbmc.Monitor()
        idle = 0
        for n in range(START_WAIT * 5):
            if st["av"]:
                break
            if st["swap_error"] or monitor.waitForAbort(0.2):
                return False
            # nothing playing and nothing opening for 2 s: Kodi gave up on it
            busy = xbmc.getCondVisibility("Player.HasMedia | Window.IsActive(busydialog) | Window.IsActive(busydialognocancel)")
            idle = 0 if busy else idle + 1
            if n > 10 and idle > 10:
                return False
        if not st["av"]:
            return False
        try:     # in case the offset wasn't taken
            if abs(p.getTime() - at) > 8:
                p.seekTime(max(0, at - 1))
        except Exception:
            pass
        return True


def answers(link):
    """does the link's server send something? Kodi freezes while it opens one that doesn't, so this is asked first,
    with the old copy still playing"""
    import urllib.parse
    import urllib.request
    url, _, opts = str(link).partition("|")
    if not url.startswith("http"):
        return True
    headers = {"User-Agent": "Kodi", "Range": "bytes=0-1023"}
    headers.update({k: v for k, v in urllib.parse.parse_qsl(opts)})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=8) as r:
            if (r.headers.get("Content-Type") or "").startswith("text/html"):
                raise ValueError("a web page")
            return bool(r.read(256))
    except Exception as e:
        log(f"the new copy's link doesn't answer ({type(e).__name__})", xbmc.LOGWARNING)
        return False


def playing_item(results, resolved, filename):
    same = [r for r in results if r.get("name") == filename]
    for r in same:
        if r is resolved:
            return r
    return same[0] if same else None


def strip_tags(s):
    import re
    return re.sub(r"\[/?(?:B|I|COLOR)[^\]]*\]", "", s)


def watched_set(tmdb_id, season):
    """the season's watched episodes, as POV has them"""
    try:
        from caches import watched_cache as ws
        from modules import settings
        info = ws.get_watched_info_tv(settings.watched_indicators())
        return {n for n in range(1, 100) if ws.get_watched_status_episode(info, str(tmdb_id), season, n)[0]}
    except Exception as e:
        log(f"no watched marks ({e})", xbmc.LOGDEBUG)
        return set()


def open_panel(xml, items, at, props, choose=None):
    from windows import location
    panel = Panel(xml, location)
    panel.setup(items, at, choose)
    for k, v in props.items():
        panel.setProperty(k, v)
    return panel


def show_panel(panel):
    """the panel over the player's controls, which hide but stay open (sd.osd.panel): Back lands on its button again"""
    HOME.setProperty("sd.osd.panel", "1")
    try:
        panel.doModal()
    finally:
        HOME.clearProperty("sd.osd.panel")


class Panel(xbmcgui.WindowXMLDialog):
    """a list at the right of the picture; OK picks, Back closes"""
    CLOSE = (xbmcgui.ACTION_PREVIOUS_MENU, xbmcgui.ACTION_NAV_BACK, xbmcgui.ACTION_STOP, xbmcgui.ACTION_PARENT_DIR)

    def setup(self, items, at, choose):
        self.items, self.at, self.choose = items, at, choose
        self.picked = self.link = self.item = None
        self.closing = self.busy = False

    def onInit(self):
        lst = self.getControl(2000)
        lst.reset()
        lst.addItems(self.items)
        lst.selectItem(self.at)
        self.setFocusId(2000)

    def say(self, text):
        self.setProperty("sd.status", text)

    def onAction(self, action):
        if action.getId() in self.CLOSE:
            self.closing = True
            self.close()
            if action.getId() == xbmcgui.ACTION_STOP:
                xbmc.executebuiltin("PlayerControl(Stop)")

    def onClick(self, control):
        if control != 2000 or self.busy:
            return
        pick = self.getControl(2000).getSelectedPosition()
        if self.choose is None:
            self.picked = pick
            return self.close()
        self.busy = True

        def work():
            done = True
            try:
                done = self.choose(self, pick)
            finally:
                self.busy = False
            if done:
                self.close()
        threading.Thread(target=work, daemon=True).start()
