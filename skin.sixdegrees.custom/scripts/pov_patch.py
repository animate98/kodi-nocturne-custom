# Small fixes to POV's own files, each file only where its lines are exactly as expected (POV 6.11); a POV update
# that changes them is left alone, and the update's files simply replace the edit. Run by install_keymap.py (once
# per Kodi session) and deploy.sh.
# - Back on the Resume / Start over question returns to the copies list, on the copy that was chosen (POV ends the
#   whole play there).
# - Up Next: a credits time of 0 (the databases' "no data") or one in the first half of the episode is ignored, so
#   the pop-up keeps to POV's own timing instead of opening at the start.
# - Stopping an episode yourself drops the queued next episode (POV played it, and the one after, in a loop);
#   it still follows when the episode ends on its own or on Up Next's Play.
# - Up Next gets the next episode's still (tikiskins.thumb), its name (tikiskins.ep_name) and the series'
#   (tikiskins.show) for the skin's card (1080i/episodes.xml).
import os

POV = "/storage/.kodi/addons/plugin.video.pov/resources/lib/"
MARK = "# sixdegrees: back to the list"
MARK2 = "# sixdegrees: up next"

EDITS = {
    "modules/player.py": [
        ("\t\t\tif bookmark == 'cancel': return progress_media() if callable(progress_media) else None\n",
         "\t\t\tif bookmark == 'cancel': return (progress_media() if callable(progress_media) else None) or 'cancel'  %s\n" % MARK),
    ],
    "modules/sources.py": [
        ("\tdef display_results(self, results):\n",
         "\tdef display_results(self, results, focus=None):  %s\n" % MARK),
        ("\t\t\tresults=results,\n\t\t\tmeta=self.meta,\n",
         "\t\t\tresults=results,\n\t\t\tfocus=focus,\n\t\t\tmeta=self.meta,\n"),
        ("\t\t\treturn POVPlayer().run(link, item.get('name'), self.meta, progress_media)\n",
         "\t\t\tplayed = POVPlayer().run(link, item.get('name'), self.meta, progress_media)  %s\n"
         "\t\t\tif played == 'cancel' and source is not None and item in results:\n"
         "\t\t\t\treturn self.display_results(results, results.index(item))\n"
         "\t\t\treturn played\n" % MARK),
    ],
    "windows/sources.py": [
        ("\t\tself.prescrape = kwargs.get('prescrape')\n",
         "\t\tself.prescrape = kwargs.get('prescrape')\n\t\tself.focus = kwargs.get('focus')  %s\n" % MARK),
        ("\t\tself.win.addItems(self.item_list)\n\t\tself.setFocusId(self.window_id)\n",
         "\t\tself.win.addItems(self.item_list)\n"
         "\t\tif self.focus is not None:\n"
         "\t\t\tfor i in range(self.win.size()):\n"
         "\t\t\t\tif self.win.getListItem(i).getProperty('source') == str(self.focus + 1): self.win.selectItem(i); break\n"
         "\t\tself.setFocusId(self.window_id)\n"),
    ],
}


# a second set, applied on its own (files the first set has already changed keep that change)
EDITS2 = {
    "indexers/segments.py": [
        ("\t\t\tif outro_start is not None:\n\t\t\t\tresult['credits'] = int(outro_start)\n",
         "\t\t\tif outro_start:  %s\n\t\t\t\tresult['credits'] = int(outro_start)\n" % MARK2, 1),
        ("\t\t\t\tif outro_start is not None:\n\t\t\t\t\tresult['credits'] = int(outro_start / 1000)\n",
         "\t\t\t\tif outro_start:\n\t\t\t\t\tresult['credits'] = int(outro_start / 1000)\n", 1),
        ("if intro_start is not None and intro_end is not None:\n\t\t\t\tresult['intro'] = (int(intro_start), ",
         "if intro_start is not None and intro_end:\n\t\t\t\tresult['intro'] = (int(intro_start), ", 1),
        ("if intro_start is not None and intro_end is not None:\n\t\t\t\t\tresult['intro'] = (int(intro_start / 1000), ",
         "if intro_start is not None and intro_end:\n\t\t\t\t\tresult['intro'] = (int(intro_start / 1000), ", 1),
    ],
    "modules/player.py": [
        ("\tdef onPlayBackStopped(self):\n\t\tself.playback_event = None\n",
         "\tdef onPlayBackStopped(self):\n\t\tself.playback_event = None\n\t\tself.user_stopped = True  %s\n" % MARK2, 1),
        ("\t\t\tif self.credits is not None and self.credits <= self.getTotalTime():\n",
         "\t\t\tif self.credits and self.getTotalTime() / 2 < self.credits <= self.getTotalTime():\n", 1),
        ("\t\t\twhile self.isPlayingVideo(): self.check_playback_events()\n",
         "\t\t\twhile self.isPlayingVideo(): self.check_playback_events()\n"
         "\t\t\tkodi_utils.sleep(300)\n"
         "\t\t\tif getattr(self, 'user_stopped', False) and not getattr(self, 'nextep_play', False):\n"
         "\t\t\t\tfrom modules.sources import Sources\n"
         "\t\t\t\tSources.nextep_params.clear()\n"
         "\t\t\t\tkodi_utils.clear_property('pov_total_autoplays')\n", 1),
    ],
    "modules/episode_tools.py": [
        ("\tSources.nextep_callback(nextep_params)\n",
         "\tif getattr(player, 'user_stopped', False): return  %s\n\tSources.nextep_callback(nextep_params)\n" % MARK2, 2),
        ("\tif action == 'play': player.stop()\n",
         "\tif action == 'play':\n\t\tplayer.nextep_play = True\n\t\tplayer.stop()\n", 2),
        ("'ep_name': ep_data['title'], 'plot': ep_data['plot']\n",
         "'ep_name': ep_data['title'], 'plot': ep_data['plot'], 'ep_thumb': ep_data.get('thumb') or ''\n", 1),
    ],
    "windows/episodes.py": [
        ("\t\tself.setProperty('tikiskins.nextep_function', self.function)\n",
         "\t\tself.setProperty('tikiskins.nextep_function', self.function)\n"
         "\t\tself.setProperty('tikiskins.thumb', self.meta.get('ep_thumb') or self.fanart)  %s\n"
         "\t\tself.setProperty('tikiskins.ep_name', self.meta.get('ep_name') or '')\n"
         "\t\tself.setProperty('tikiskins.show', self.meta.get('title') or '')\n" % MARK2, 1),
    ],
}


def apply(edits_by_file, mark):
    done = []
    for rel, edits in edits_by_file.items():
        path = POV + rel
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except OSError:
            continue
        if mark in text:
            continue
        if not all(text.count(e[0]) == (e[2] if len(e) > 2 else 1) for e in edits):
            continue
        for e in edits:
            text = text.replace(e[0], e[1])
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        done.append(rel)
    return done


def patch():
    return apply(EDITS, MARK) + apply(EDITS2, MARK2)


if __name__ == "__main__":
    print(patch())
