"""Passe-partout grid helper: one page of a POV list, with small posters.

    plugin://plugin.video.ppgrid/?mode=build_movie_list&action=tmdb_movies_trending&new_page=2

The parameters are POV's own. POV's list code runs here, in this add-on's Python - not as a second plugin call:
Kodi 22 RC's Python crashes when two add-on interpreters start or stop together, and asking POV for the list
would be exactly that. Every title gets art "gridposter" = the TMDb poster at w342 (POV's "poster" stays as it
is, full size, for the info page). POV's "Next page" item is left out, and the play links stay POV's.

Six Degrees Custom's map (skin.sixdegrees.custom) also comes from here, as POV-built films:

    ?mode=sd_station&tmdb_id=N             the centre film, with director.0(.id), cast.0-3.name(.id), genre.0(.id)
    ?mode=sd_line&kind=dir|cast|yg&...     a line: a person's films (id=person) or year + genre (year=, genre=),
                                           most popular first, without the centre film (exclude=); when done it
                                           sets Window(Home).Property(sd.loaded.<tag>) = exclude, so the skin can
                                           load the next line only then (Kodi 22 RC: one Python at a time)
    ?mode=sd_surprise                      a few random films from a random Trending / Popular page
"""
import re
import sys

import xbmcaddon
import xbmcplugin
import xbmcvfs

POV = "plugin.video.pov"

# POV's code asks Kodi "which add-on am I?" through xbmcaddon.Addon(); here that would be this helper
_Addon = xbmcaddon.Addon
xbmcaddon.Addon = lambda id="", *a, **k: _Addon(id or POV)

sys.path.insert(0, xbmcvfs.translatePath(f"special://home/addons/{POV}/resources/lib"))

from urllib.parse import parse_qsl  # noqa: E402
from modules import kodi_utils  # noqa: E402

SMALL = re.compile(r"(image\.tmdb\.org/t/p/)[^/]+/")


def add_items(handle, item_list):
    for _url, listitem, _folder in item_list:
        poster = listitem.getArt("poster")
        if poster and "image.tmdb.org/t/p/" in poster:
            listitem.setArt({"gridposter": SMALL.sub(r"\1w342/", poster)})
    xbmcplugin.addDirectoryItems(handle, item_list)


def add_dir(handle, url_params, *args, **kwargs):
    if "new_page" in url_params:
        return  # one page per call: the grid pages itself
    return _add_dir(handle, url_params, *args, **kwargs)


_add_dir = kodi_utils.add_dir
kodi_utils.add_items = add_items
kodi_utils.add_dir = add_dir
kodi_utils.set_view_mode = lambda *a, **k: None   # the skin's window, not a view to switch

LINE_MAX = 30


def build_ids(handle, ids, extra=None):
    """POV's own film items for these TMDb ids, in this order"""
    from menus.movies import Menu
    items = Menu({"mode": "build_movie_list", "action": "sd_map", "list": ids}).build_movies_results()
    if extra:
        for _u, li, _f in items:
            extra(li)
    add_items(handle, items)


def end(handle):
    xbmcplugin.setContent(handle, "movies")
    xbmcplugin.endOfDirectory(handle, cacheToDisc=False)


def sd_station(handle, params):
    from indexers import tmdb_api
    from modules import settings
    tmdb_id = params.get("tmdb_id")
    lang = settings.get_language()
    from caches.main_cache import cache_object
    data = cache_object(tmdb_api.movie_details, f"sd_station_{tmdb_id}_{lang}", [tmdb_id, lang], expiration=168) or {}
    crew = data.get("credits", {}).get("crew", [])
    cast = [c for c in data.get("credits", {}).get("cast", []) if c.get("name")]
    directors = [c for c in crew if c.get("job") == "Director"]
    genres = data.get("genres", [])
    props = {"sd.tmdb": str(tmdb_id), "year": (data.get("release_date") or "")[:4]}
    if directors:
        props.update({"director.0": directors[0]["name"], "director.0.id": str(directors[0]["id"])})
    for n, c in enumerate(cast[:4]):
        props.update({f"cast.{n}.name": c["name"], f"cast.{n}.id": str(c["id"])})
    if genres:
        props.update({"genre.0": genres[0]["name"], "genre.0.id": str(genres[0]["id"])})
    build_ids(handle, [tmdb_id], lambda li: [li.setProperty(k, v) for k, v in props.items()])
    end(handle)
    if params.get("tag"):
        import xbmcgui
        xbmcgui.Window(10000).setProperty(f"sd.loaded.{params['tag']}", params.get("stamp", str(tmdb_id)))


def sd_line(handle, params):
    from indexers import tmdb_api
    kind, exclude = params.get("kind"), str(params.get("exclude", ""))
    ids = []
    if kind in ("dir", "cast") and params.get("id"):
        person = tmdb_api.tmdb_people_full_info(params["id"]) or {}
        credits = person.get("combined_credits", {})
        if kind == "dir":
            pool = [c for c in credits.get("crew", []) if c.get("job") == "Director"]
        else:
            pool = [c for c in credits.get("cast", [])
                    if 99 not in c.get("genre_ids", []) and "self" not in (c.get("character") or "").lower()]
        pool = [c for c in pool if c.get("media_type") == "movie" and c.get("poster_path")]
        pool.sort(key=lambda c: c.get("popularity") or 0, reverse=True)
        for c in pool:
            if str(c["id"]) != exclude and c["id"] not in ids:
                ids.append(c["id"])
    elif kind == "yg" and params.get("year") and params.get("genre"):
        query = (f"discover/movie?primary_release_year={params['year']}&with_genres={params['genre']}"
                 "&sort_by=popularity.desc&include_adult=false&page=%s")
        data = tmdb_api.tmdb_media_discover(query, 1) or {}
        ids = [r["id"] for r in data.get("results", []) if str(r["id"]) != exclude and r.get("poster_path")]
    if ids:
        build_ids(handle, ids[:LINE_MAX])
    end(handle)
    if params.get("tag"):
        import xbmcgui
        xbmcgui.Window(10000).setProperty(f"sd.loaded.{params['tag']}", params.get("stamp", exclude))


def sd_surprise(handle, params):
    import random
    from indexers import tmdb_api
    fn = random.choice([tmdb_api.tmdb_movies_trending, tmdb_api.tmdb_movies_popular])
    data = fn(random.randint(1, 5)) or {}
    ids = [r["id"] for r in data.get("results", []) if r.get("poster_path")]
    random.shuffle(ids)
    build_ids(handle, ids[:int(params.get("count", 6))])
    end(handle)
    if params.get("tag"):
        import xbmcgui
        xbmcgui.Window(10000).setProperty(f"sd.loaded.{params['tag']}", params.get("stamp", "1"))


SD_ROUTES = {"sd_station": sd_station, "sd_line": sd_line, "sd_surprise": sd_surprise}

ROUTES = {
    "build_movie_list": ("menus.movies", "Menu"),
    "build_tvshow_list": ("menus.tvshows", "Menu"),
}

params = dict(parse_qsl(sys.argv[2][1:]))
if params.get("query"):   # Six Degrees Custom's search passes its URL-encoded query in JSON quotes
    params["query"] = params["query"].strip().strip('"')
route = ROUTES.get(params.get("mode"))
if params.get("mode") in SD_ROUTES:
    SD_ROUTES[params["mode"]](int(sys.argv[1]), params)
elif route:
    module = __import__(route[0], fromlist=[route[1]])
    getattr(module, route[1])(params).run()
    if params.get("tag"):   # Six Degrees Custom's Home loads its lists one at a time (see sd_line)
        import xbmcgui
        xbmcgui.Window(10000).setProperty(f"sd.loaded.{params['tag']}", params.get("stamp", "1"))
else:
    xbmcplugin.endOfDirectory(int(sys.argv[1]), succeeded=False)
