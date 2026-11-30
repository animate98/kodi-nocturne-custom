"""Six Degrees Custom's Home collections: which catalogs map onto TMDb / Trakt (no Kodi imports: the skin's
generator, tools/make_sd_hub.py, uses it too). native(type, catalogId) -> how to build it here, or None for the
user's Xperience add-on."""
import re
import time


# ---- native: TMDb / Trakt through POV ----------------------------------------------------------------------------
# streaming services: TMDb watch providers (US) and, for "originals", the network
# (checked against the user's Xperience lists, page 1 by title: median overlap 0.8. Left to Xperience where TMDb
# disagreed: Paramount+'s provider, Disney Animation, studios' series, airing today, K-drama / Bollywood /
# adventure / documentary series)
PROVIDER = {"netflix": 8, "prime": 9, "disney": 337, "hbo": 1899, "apple": 350, "hulu": 15, "peacock": 386,
            "shudder": 99, "crunchyroll": 283}
NETWORK = {"netflix": 213, "prime": 1024, "disney": 2739, "hbo": 3186, "apple": 2552, "paramount": 4330, "hulu": 453,
           "peacock": 3353}
# the streaming services' TMDb networks, for the grid's header logo (hub.service_logo); Shudder has none on TMDb
LOGO_NETWORK = {**NETWORK, "crunchyroll": 1112, "mgm": 6219, "discovery": 4353}


def streaming_service(tabs):
    """'netflix' for a folder whose catalogs ([type, catalogId, label], ...) are a streaming service's
    (streaming_netflix_movies, ...); '' otherwise"""
    for tab in tabs:
        m = re.match(r"streaming_([a-z]+?)_(?:latest_|toprated_|originals_)?(?:movies|series)$", tab[1])
        if m:
            return m.group(1)
    return ""


def folder_service(tabs):
    """the streaming service, when TMDb has its logo (LOGO_NETWORK); '' otherwise"""
    svc = streaming_service(tabs)
    return svc if svc in LOGO_NETWORK else ""
COMPANY = {"a24": 41077, "pixar": 3, "ghibli": 10342, "lucasfilm": 1, "warner": 174,
           "blumhouse": 3172, "universal": 33, "sony": 34, "paramount": 4, "marvel": 420}
MOVIE_GENRE = {"action": 28, "comedy": 35, "drama": 18, "scifi": 878, "horror": 27, "crime": 80, "fantasy": 14,
               "mystery": 9648, "romance": 10749, "thriller": 53, "documentary": 99, "animation": 16, "westerns": 37,
               "war": 10752, "adventure": 12, "family": 10751, "history": 36, "musicals": 10402,
               "romantic_comedy": "10749,35"}
TV_GENRE = {"action": 10759, "comedy": 35, "drama": 18, "scifi": 10765, "crime": 80, "fantasy": 10765,
            "mystery": 9648, "animation": 16, "westerns": 37, "war": 10768, "family": 10751}
LANGUAGE = {"bollywood": "with_original_language=hi", "kdrama": "with_original_language=ko",
            "anime": "with_genres=16&with_original_language=ja"}
DIRECTOR = {"tarantino": 138, "nolan": 525, "spielberg": 488, "scorsese": 1032, "fincher": 7467,
            "villeneuve": 137427, "kubrick": 240, "hitchcock": 2636, "anderson": 5655, "burton": 510, "coen": 1223,
            "del_toro": 10828}
COLLECTION = {"harry_potter": "Harry Potter", "lord_of_the_rings": "The Lord of the Rings", "star_wars": "Star Wars",
              "hobbit": "The Hobbit", "bond": "James Bond", "mission_impossible": "Mission: Impossible",
              "indiana_jones": "Indiana Jones", "jurassic_park": "Jurassic Park", "fast_furious": "The Fast and the Furious",
              "john_wick": "John Wick", "matrix": "The Matrix", "alien": "Alien", "terminator": "The Terminator",
              "dune": "Dune", "avatar": "Avatar"}
POV_LIST = {"trakt_trending_movies": ("build_movie_list", "trakt_movies_trending"),
            "trakt_trending_series": ("build_tvshow_list", "trakt_tv_trending"),
            "trending_movies": ("build_movie_list", "tmdb_movies_trending"),
            "trending_series": ("build_tvshow_list", "tmdb_tv_trending"),
            "tmdb_popular_movies": ("build_movie_list", "tmdb_movies_popular"),
            "tmdb_popular_series": ("build_tvshow_list", "tmdb_tv_popular")}
ENDPOINT = {"now_playing_movies": "movie/now_playing?region=US&page=%s", "upcoming_movies": "movie/upcoming?region=US&page=%s",
            "on_the_air_series": "tv/on_the_air?page=%s"}


def today():
    return time.strftime("%Y-%m-%d")


def discover(kind, filters, variant):
    """a discover query (page = %s) for movie / tv: plain = popular, latest = newest released, toprated = best voted"""
    date = "primary_release_date" if kind == "movie" else "first_air_date"
    if variant == "latest":
        order = f"sort_by={date}.desc&{date}.lte={today()}&vote_count.gte=10"
    elif variant == "toprated":
        order = f"sort_by=vote_average.desc&vote_count.gte={800 if kind == 'movie' else 200}"
    else:
        order = "sort_by=popularity.desc"
    return f"discover/{kind}?{filters}&{order}&include_adult=false&page=%s"


def native(typ, cat):
    """("pov", mode, action) | ("tmdb", query) | ("director", id) | ("collection", name) | None (Xperience)"""
    kind = "movie" if typ == "movie" else "tv"
    if cat in POV_LIST:
        return ("pov",) + POV_LIST[cat]
    if cat in ENDPOINT:
        return ("tmdb", ENDPOINT[cat])
    m = re.fullmatch(r"(?:streaming_(\w+?)(?:_(latest|toprated|originals))?|snoak_latest_(\w+?))_(movies|series)", cat)
    if m:
        svc = m.group(1) or m.group(3)
        variant = "latest" if m.group(3) else m.group(2)
        if variant == "originals":
            return ("tmdb", discover("tv", f"with_networks={NETWORK[svc]}", "")) if svc in NETWORK and kind == "tv" else None
        if svc in PROVIDER:
            return ("tmdb", discover(kind, f"with_watch_providers={PROVIDER[svc]}&watch_region=US", variant))
        return None
    m = re.fullmatch(r"studio_(\w+?)(?:_(latest|toprated))?_(movies|series)", cat)
    if m and m.group(1) in COMPANY and kind == "movie":
        return ("tmdb", discover(kind, f"with_companies={COMPANY[m.group(1)]}", m.group(2)))
    m = re.fullmatch(r"decade_(\d{4})s(_and_before)?(?:_(toprated))?_(movies|series)", cat)
    if m:
        y = int(m.group(1))
        date = "primary_release_date" if kind == "movie" else "first_air_date"
        rng = (f"{date}.lte={y + 9}-12-31" if m.group(2) else f"{date}.gte={y}-01-01&{date}.lte={y + 9}-12-31")
        return ("tmdb", discover(kind, rng, m.group(3)))
    m = re.fullmatch(r"genre_(\w+?)(?:_(latest|toprated|popular))?_(movies|series)", cat)
    if m:
        g, variant = m.group(1), m.group(2) if m.group(2) != "popular" else ""
        if g in LANGUAGE and (g == "anime" or kind == "movie"):
            return ("tmdb", discover(kind, LANGUAGE[g], variant))
        table = MOVIE_GENRE if kind == "movie" else TV_GENRE
        if g in table:
            return ("tmdb", discover(kind, f"with_genres={table[g]}", variant))
        return None
    m = re.fullmatch(r"director_(\w+)_movies", cat)
    if m and m.group(1) in DIRECTOR:
        return ("director", DIRECTOR[m.group(1)])
    m = re.fullmatch(r"collection_(\w+)", cat)
    if m and m.group(1) in COLLECTION:
        return ("collection", COLLECTION[m.group(1)])
    return None


