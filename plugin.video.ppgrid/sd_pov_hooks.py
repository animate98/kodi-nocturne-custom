"""Six Degrees Custom's fixes to POV, applied while POV runs (not by editing its files).

POV's router.py imports this module (one line pov_inject.py, next to it, adds at its top).
Each fix wraps one of POV's functions by name when POV's module is imported; if a POV update renames or removes it,
that fix is skipped (and logged) and POV runs as it is. POV keeps its Python between calls
(reuselanguageinvoker), so modules already loaded are wrapped at once and nothing is wrapped twice.

- Back on the Resume / Start over question reopens the copies list on the copy that was chosen (POV ends the play).
- Up Next ignores a credits time of 0 (the credits databases' "no data") or one in the first half of the episode,
  so the pop-up keeps to POV's own timing instead of opening at the start.
- Stopping an episode yourself drops the queued next episode (POV played it, and the one after, in a loop); it
  still follows when the episode ends on its own or on Up Next's Play.
- Up Next's window gets the next episode's still, name and series (tikiskins.thumb / .ep_name / .show) for the
  skin's card (1080i/episodes.xml).
- The copies list and the loading / Resume screens get the episode (tikiskins[.source_progress].sd.episode / .epname).
- Back out of the copies list sets Window(Home) sd.pov.back (cleared when the next play flow starts): the skin's
  hand-off cover ("Looking for copies...") steps aside at once instead of showing on the way back.
- While POV's play flow runs, Window(Home) sd.pov.busy is set: the skin waits with Continue Watching's reload.
- The player's Episodes and Sources panels (sd_player.py): the copies POV found are kept while it plays, and while a
  copy is being switched POV's loop waits and the old one's stop isn't taken as the end.
- Up Next: Back hides the card and calls the next episode off (this one plays to its end, then nothing follows -
  Continue Watching has the next one); the remote's Stop key there stops and goes Home, as the card's Stop does
  (Window(Home) sd.go.home, Timers.xml). Play now and an ignored countdown still go on to the next episode.
"""
import functools
import importlib.abc
import sys

import xbmc
import xbmcgui

TAG = "Six Degrees Custom: POV hook"
DONE = "_sd_hooked"
# one playback's state (POV's player, its next-episode thread and the copies list share the interpreter)
state = {"stopped": False, "ended": False, "nextep_play": False, "cancelled": False, "focus": None,
         "quiet_cancel": False,
         # the player panels (sd_player.py): the copies found, the one last resolved, a switch under way
         "results": None, "resolved": None, "picked": None, "swap": False, "av": False, "swap_error": False,
         "swap_stops": 0, "swap_user_stop": False}


def log(msg, level=xbmc.LOGINFO):
    xbmc.log(f"{TAG}: {msg}", level)


def wrap(owner, name, make):
    """owner.name = make(original); skipped (logged) when POV has no such function"""
    orig = getattr(owner, name, None)
    if orig is None or not callable(orig):
        log(f"{getattr(owner, '__name__', owner)}.{name} not found, that fix is off", xbmc.LOGWARNING)
        return False
    if getattr(orig, DONE, False):
        return True
    new = make(orig)
    functools.update_wrapper(new, orig)
    setattr(new, DONE, True)
    setattr(owner, name, new)
    return True



def subclass(mod, cls_name, makers):
    """mod.cls_name = a subclass whose methods wrap the original ones (make(original) for each name in makers).
    POV's player and windows are built on Kodi's own classes, whose methods can't be replaced in place; POV creates
    them through its module (POVPlayer(), create_window(('windows.sources', 'SourceResults'), ...)), so the subclass
    is what it gets. A missing method is skipped (logged); nothing is wrapped twice."""
    base = getattr(mod, cls_name, None)
    if base is None:
        log(f"{mod.__name__}.{cls_name} not found, its fixes are off", xbmc.LOGWARNING)
        return None
    if base.__dict__.get(DONE):
        return base
    attrs = {DONE: True, "__module__": base.__module__, "__doc__": base.__doc__}
    for name, make in makers.items():
        orig = getattr(base, name, None)
        if orig is None or not callable(orig):
            log(f"{cls_name}.{name} not found, that fix is off", xbmc.LOGWARNING)
            continue
        new = make(orig)
        functools.update_wrapper(new, orig)
        attrs[name] = new
    sub = type(cls_name, (base,), attrs)
    setattr(mod, cls_name, sub)
    return sub


# --- modules.player -------------------------------------------------------------------------------------------

def hook_player(mod):
    def stopped(orig):
        def f(self, *a, **k):
            if state["swap"]:       # a copy being switched (sd_player.py): not a stop
                return None
            state["stopped"] = True
            return orig(self, *a, **k)
        return f

    def ended(orig):
        def f(self, *a, **k):
            if state["swap"]:
                return None
            state["ended"] = True
            return orig(self, *a, **k)
        return f

    def started(orig):
        def f(self, *a, **k):
            state["av"] = True
            return orig(self, *a, **k)
        return f

    def error(orig):
        def f(self, *a, **k):
            if state["swap"]:
                state["swap_error"] = True
                return None
            return orig(self, *a, **k)
        return f

    def playing(orig):
        # POV's loop runs while this is true: hold it while a copy is being switched
        def f(self, *a, **k):
            for _ in range(800):
                if not state["swap"]:
                    break
                xbmc.sleep(100)
            return orig(self, *a, **k)
        return f

    def bookmarks(orig):
        def f(self, *a, **k):
            r = orig(self, *a, **k)
            if r == "cancel":
                state["cancelled"] = True
            return r
        return f

    def run(orig):
        def f(self, *a, **k):
            state.update(stopped=False, ended=False, nextep_play=False, cancelled=False, picked=None, swap=False)
            watch = None
            try:
                import sd_player
                watch = sd_player.Watch(self, state, a[0] if a else k.get("url"), (a[1] if len(a) > 1 else k.get("filename")))
                watch.start()
            except Exception as e:
                log(f"player panels off ({e})", xbmc.LOGWARNING)
            try:
                r = orig(self, *a, **k)
            finally:
                if watch is not None:
                    watch.done = True
            if state["cancelled"]:
                return "sd_cancel"
            # stopped by hand (not by Up Next's Play): no next episode. Kodi's stopped / ended callback can come a
            # moment after POV's loop sees the end (it runs on this thread, in Kodi's waits): wait up to 2 s for it
            for _ in range(20):
                if state["stopped"] or state["ended"]:
                    break
                xbmc.sleep(100)
            if state["stopped"] and not state["nextep_play"]:
                try:
                    from modules.sources import Sources
                    if Sources.nextep_params:
                        log("playback stopped, the queued next episode is dropped")
                    Sources.nextep_params.clear()
                    xbmc.executebuiltin("ClearProperty(pov_total_autoplays,10000)")
                except Exception as e:
                    log(f"couldn't drop the next episode ({e})", xbmc.LOGWARNING)
            return r
        return f

    def info_next(orig):
        def f(self, *a, **k):
            try:
                credits, total = getattr(self, "credits", None), self.getTotalTime()
                if credits is not None and not (credits and total / 2 < credits <= total):
                    log(f"credits time {credits} s of {int(total)} s ignored")
                    self.credits = None
            except Exception:
                pass
            return orig(self, *a, **k)
        return f
    subclass(mod, "POVPlayer", {"onPlayBackStopped": stopped, "onPlayBackEnded": ended, "check_bookmarks": bookmarks,
                                "run": run, "info_next_ep": info_next, "onAVStarted": started,
                                "onPlayBackError": error, "isPlayingVideo": playing})


# --- modules.sources ------------------------------------------------------------------------------------------

def hook_sources(mod):
    src = getattr(mod, "Sources", None)
    if src is None:
        log("Sources not found, the copies-list fixes are off", xbmc.LOGWARNING)
        return
    try:
        from modules import player
        if getattr(mod, "POVPlayer", None) is not None and getattr(player, "POVPlayer", None) is not None:
            mod.POVPlayer = player.POVPlayer
    except Exception:
        pass

    def factory(orig):
        def f(cls, *a, **k):
            # a new play: nothing left over from the last one (POV's Python, and this queue, outlive a call)
            state.update(stopped=False, nextep_play=False, cancelled=False, focus=None)
            try:
                cls.nextep_params.clear()
            except Exception:
                pass
            # the whole play flow (copies, playback, the next episodes) runs here: the skin holds its add-on lists'
            # reloads meanwhile (Window(Home) sd.pov.busy) - Kodi 22 RC loses a load started alongside this Python
            home = xbmcgui.Window(10000)
            home.setProperty("sd.pov.busy", "1")
            home.clearProperty("sd.pov.back")   # a new play flow: the skin's hand-off cover may show again
            try:
                return orig(cls, *a, **k)
            finally:
                home.clearProperty("sd.pov.busy")
        return f
    # classmethods: wrap the bound function and put it back as a classmethod
    raw = src.__dict__.get("factory")
    if isinstance(raw, classmethod) and not getattr(raw.__func__, DONE, False):
        fn = factory(raw.__func__)
        functools.update_wrapper(fn, raw.__func__)
        setattr(fn, DONE, True)
        src.factory = classmethod(fn)

    raw = src.__dict__.get("nextep_callback")
    if isinstance(raw, classmethod) and not getattr(raw.__func__, DONE, False):
        orig_cb = raw.__func__

        def callback(cls, params):
            # an episode was picked in the player's panel: not the one POV had in mind as well
            if state["picked"] is not None and params is not state["picked"]:
                return None
            # the next episode was found after playback was stopped by hand
            if state["stopped"] and not state["nextep_play"]:
                log("playback already stopped, the next episode isn't queued")
                return
            return orig_cb(cls, params)
        functools.update_wrapper(callback, orig_cb)
        setattr(callback, DONE, True)
        src.nextep_callback = classmethod(callback)

    # the copy POV plays: the last one it resolved (the copies list can hold the same name twice)
    base = getattr(mod, "Source", None)
    if base is not None and not getattr(base, DONE, False):
        def source(item, *a, **k):
            state["resolved"] = item
            return base(item, *a, **k)
        setattr(source, DONE, True)
        mod.Source = source

    def play_file(orig):
        def f(self, results, source=None, *a, **k):
            if not getattr(self, "background", False):
                state["results"] = results
            r = orig(self, results, source, *a, **k)
            if r == "sd_cancel":
                state["cancelled"] = False
                if source is not None and source in results and hasattr(self, "display_results"):
                    state["focus"] = results.index(source)
                    return self.display_results(results)
                return None
            return r
        return f
    wrap(src, "play_file", play_file)


# --- the episode on POV's copies list and loading / Resume screens -----------------------------------------------

def episode_props(prefix):
    """set_properties' wrapper: <prefix>.episode ("S6 E5") and <prefix>.epname for an episode, both empty for a film"""
    def make(orig):
        def f(self, *a, **k):
            r = orig(self, *a, **k)
            try:
                meta = getattr(self, "meta", None) or {}
                s, e = meta.get("season"), meta.get("episode")
                is_ep = meta.get("mediatype") == "episode" and s not in (None, "") and e not in (None, "")
                self.setProperty(f"{prefix}.episode", f"S{s} E{e}" if is_ep else "")
                self.setProperty(f"{prefix}.epname", (meta.get("ep_name") or "") if is_ep else "")
            except Exception as ex:
                log(f"no episode details ({ex})", xbmc.LOGDEBUG)
            return r
        return f
    return make


def hook_progress(mod):
    subclass(mod, "ProgressMedia", {"set_properties": episode_props("tikiskins.source_progress.sd")})


# --- windows.sources ------------------------------------------------------------------------------------------

def hook_results(mod):
    def on_init(orig):
        def f(self, *a, **k):
            r = orig(self, *a, **k)
            focus, state["focus"] = state["focus"], None
            if focus is not None:
                try:
                    ctl = getattr(self, "win", None) or self.getControl(self.window_id)
                    for i in range(ctl.size()):
                        if ctl.getListItem(i).getProperty("source") == str(focus + 1):
                            ctl.selectItem(i)
                            break
                except Exception as e:
                    log(f"couldn't select the copy ({e})", xbmc.LOGWARNING)
            return r
        return f
    def on_action(orig):
        def f(self, action, *a, **k):
            try:
                if action in getattr(self, "closing_actions", ()) and not getattr(self, "filter_applied", False):
                    # Back out of the copies: the skin's hand-off cover ("Looking for copies...") is for the way
                    # forward only - drop it now, not a second later (Window(Home) sd.pov.back)
                    home = xbmcgui.Window(10000)
                    home.setProperty("sd.pov.back", "1")
                    for p in ("sd.playcover", "sd.playcover.seen", "pp.play", "pp.hold"):
                        home.clearProperty(p)
            except Exception as e:
                log(f"copies list Back failed ({e})", xbmc.LOGWARNING)
            return orig(self, action, *a, **k)
        return f
    subclass(mod, "SourceResults", {"onInit": on_init, "onAction": on_action,
                                    "set_properties": episode_props("tikiskins.sd")})


# --- modules.episode_tools ------------------------------------------------------------------------------------

def hook_episodes(mod):
    def control(orig):
        def f(*a, **k):
            r = orig(*a, **k)
            if r == "play":
                state["nextep_play"] = True
            return r
        return f
    # Up Next's Play (both the autoplay and the autoscrape paths) stops this episode to start the next
    wrap(mod, "_control_playback", control)
    wrap(mod, "_continue_action", control)

    def next_info(orig):
        def f(meta, *a, **k):
            nmeta, params = orig(meta, *a, **k)
            try:
                if isinstance(params, dict) and isinstance(nmeta, dict):
                    from indexers.metadata import season_episodes_meta
                    from modules.settings import metadata_user_info
                    eps = season_episodes_meta(params["season"], nmeta, metadata_user_info()) or []
                    ep = next((e for e in eps if e.get("episode") == params["episode"]), {})
                    nmeta["sd_thumb"] = ep.get("thumb") or ""
            except Exception as e:
                log(f"no still for the next episode ({e})", xbmc.LOGDEBUG)
            return nmeta, params
        return f
    wrap(mod, "nextep_playback_info", next_info)

    def quiet(orig):
        def f(*a, **k):
            if state["quiet_cancel"] and a and a[0] == 32736:
                state["quiet_cancel"] = False
                return None
            return orig(*a, **k)
        return f
    ku = getattr(mod, "kodi_utils", None)
    if ku is not None:
        wrap(ku, "notification", quiet)


# --- windows.episodes -----------------------------------------------------------------------------------------

def hook_nextep(mod):
    def props(orig):
        def f(self, *a, **k):
            r = orig(self, *a, **k)
            try:
                meta = getattr(self, "meta", None) or {}
                fanart = getattr(self, "fanart", "") or ""
                self.setProperty("tikiskins.thumb", meta.get("sd_thumb") or fanart)
                self.setProperty("tikiskins.ep_name", meta.get("ep_name") or "")
                self.setProperty("tikiskins.show", meta.get("title") or "")
            except Exception as e:
                log(f"Up Next's card details failed ({e})", xbmc.LOGWARNING)
            return r
        return f
    def on_action(orig):
        def f(self, action, *a, **k):
            try:
                if getattr(self, "function", "") == "next_ep" and action in getattr(self, "closing_actions", ()):
                    # Back: no next episode (quietly - POV says "Cancelled" otherwise); Stop: and stop, then Home
                    state["quiet_cancel"] = True
                    self.selected, self.closed = "cancel", True
                    if action == xbmcgui.ACTION_STOP:
                        xbmcgui.Window(10000).setProperty("sd.go.home", "1")
                        xbmc.executebuiltin("PlayerControl(Stop)")
                    self.close()
                    return None
            except Exception as e:
                log(f"Up Next's Back failed ({e})", xbmc.LOGWARNING)
            return orig(self, action, *a, **k)
        return f
    subclass(mod, "NextEpisode", {"set_properties": props, "onAction": on_action})


HOOKS = {"modules.player": hook_player, "modules.sources": hook_sources, "windows.sources": hook_results,
         "windows.progress": hook_progress,
         "modules.episode_tools": hook_episodes, "windows.episodes": hook_nextep}


def apply(name, module):
    try:
        HOOKS[name](module)
    except Exception as e:
        log(f"{name} not hooked ({e})", xbmc.LOGWARNING)


class _Finder(importlib.abc.MetaPathFinder):
    """wraps POV's modules right after they load"""
    def find_spec(self, name, path, target=None):
        if name not in HOOKS:
            return None
        for finder in sys.meta_path:
            if finder is self or not hasattr(finder, "find_spec"):
                continue
            spec = finder.find_spec(name, path, target)
            if spec is not None:
                break
        else:
            return None
        loader = spec.loader
        if loader is None or not hasattr(loader, "exec_module"):
            return spec
        run = loader.exec_module

        def exec_module(module):
            run(module)
            apply(name, module)
        loader.exec_module = exec_module
        return spec


def install():
    if not any(getattr(f, "_sd", False) for f in sys.meta_path):
        finder = _Finder()
        finder._sd = True
        sys.meta_path.insert(0, finder)
    for name in HOOKS:
        if name in sys.modules:
            apply(name, sys.modules[name])


install()
