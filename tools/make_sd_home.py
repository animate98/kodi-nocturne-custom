#!/usr/bin/env python3
"""Six Degrees Custom's Home: skin.sixdegrees.custom/1080i/Includes_HomeLines.xml

    Home · Movies · Series                    (Home_Tabs: the tabs switch as the focus lands on them)
    ●  Trending this week                     the active line: its films, the big name and the preview below
    ┃   [▢][▣][▢][▢][▢][▢][▢][See all]
    ┃   The Hunger Games: Sunrise on the Reaping
    ┃   Francis Lawrence · 2026 · ★ 7.8
    ┃                                          ┌─ (Home_MiniMap: the four lines out, a count box at each end)
    ○  Popular                                the next line
    ○  Trending on Trakt                      the one after (dimmer)
    ┃

Every POV list is a line, threaded on one vertical spine (the spine stops at the first and the last station).
Up / Down move between lines: sd.hline (Movies, 0...) and sd.hline.tv (Series, 100...), so each tab keeps its
place. The active line's films come from the grid helper (home=1: the properties Home's preview and boarding read;
seeall=1: a "See all" station at the end, which opens that list a page at a time). Only the active line loads (one
plugin call at a time: Kodi 22 RC). A line with nothing on it says so; button 9108 holds the focus there, so Up /
Down still work. List 9110 keeps its id: the preview timer and the boarding (OK) work as before.

Also here: Home_Tabs (the Home / Movies / Series words), Home_HomePage (Home's "still in progress" page) and the
timers (Timers.xml, between the BEGIN / END marks).

Run from the repo root:  python3 tools/make_sd_home.py
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "skin.sixdegrees.custom/1080i/Includes_HomeLines.xml"
HELPER = "plugin://plugin.video.ppgrid/?home=1&amp;"
SECTION = "Window(Home).Property(sixdegrees.section)"
MOVIE_LINES = [  # (name, helper query, colour, See all)
    ("Tonight's surprise", "mode=sd_surprise&amp;count=14", "l_route", False),
    ("Continue watching", "mode=build_movie_list&amp;action=in_progress_movies", "l_dir", True),
    ("Trending this week", "mode=build_movie_list&amp;action=tmdb_movies_trending", "l_lead", True),
    ("Popular", "mode=build_movie_list&amp;action=tmdb_movies_popular", "l_co", True),
    ("Trending on Trakt", "mode=build_movie_list&amp;action=trakt_movies_trending", "l_yg", True),
    ("Most watched", "mode=build_movie_list&amp;action=trakt_movies_most_watched", "l_own", True),
    ("Premieres", "mode=build_movie_list&amp;action=tmdb_movies_premieres", "l_dir", True),
    ("Latest releases", "mode=build_movie_list&amp;action=tmdb_movies_latest_releases", "l_lead", True),
    ("Upcoming", "mode=build_movie_list&amp;action=tmdb_movies_upcoming", "l_co", True),
    ("Blockbusters", "mode=build_movie_list&amp;action=tmdb_movies_blockbusters", "l_yg", True),
    ("Oscar winners", "mode=build_movie_list&amp;action=tmdb_oscar_winners", "l_own", True),
    ("Watched", "mode=build_movie_list&amp;action=watched_movies", "l_route", True),
]
TV_LINES = [
    ("Tonight's surprise", "mode=sd_surprise&amp;media=tvshows&amp;count=14", "l_route", False),
    ("Continue watching", "mode=build_tvshow_list&amp;action=in_progress_tvshows", "l_dir", True),
    ("Trending this week", "mode=build_tvshow_list&amp;action=tmdb_tv_trending", "l_lead", True),
    ("Popular", "mode=build_tvshow_list&amp;action=tmdb_tv_popular", "l_co", True),
    ("Trending on Trakt", "mode=build_tvshow_list&amp;action=trakt_tv_trending", "l_yg", True),
    ("Most watched", "mode=build_tvshow_list&amp;action=trakt_tv_most_watched", "l_own", True),
    ("Premieres", "mode=build_tvshow_list&amp;action=tmdb_tv_premieres", "l_dir", True),
    ("Upcoming", "mode=build_tvshow_list&amp;action=tmdb_tv_upcoming", "l_lead", True),
    ("Anime", "mode=build_tvshow_list&amp;action=tmdb_tvanime_popular", "l_co", True),
    ("Watched", "mode=build_tvshow_list&amp;action=watched_tvshows", "l_yg", True),
]
KINDS = [  # (kind, its lines, the state property, its first value, its section condition, its tab)
    ("movies", MOVIE_LINES, "sd.hline", 0, f"!String.IsEqual({SECTION},tvshows)", 9001),
    ("tvshows", TV_LINES, "sd.hline.tv", 100, f"String.IsEqual({SECTION},tvshows)", 9002),
]
SPINE_X = 89
TITLE_Y = 200          # the active line's station
NEXT_Y = (892, 960)    # the next two lines' stations
LIST_TOP, POSTER_W, POSTER_H, GAP = 284, 184, 276, 32
ITEM_W, PAD = POSTER_W + GAP, GAP // 2   # PAD: the poster's inset in its item
EMPTY = "We're still working on this route."


def prop(k):
    return f"Window(Home).Property({k[2]})"


def is_line(k, n):
    return f"[{k[4]} + String.IsEqual({prop(k)},{k[3] + n})]"


def any_line(pick):
    """the active line is pick(len(lines)) from its end / start, either tab"""
    return " | ".join(is_line(k, pick(len(k[1]))) for k in KINDS if 0 <= pick(len(k[1])) < len(k[1]))


LOADED = " | ".join(f"[{k[4]} + String.IsEqual(Window(Home).Property(sd.loaded.hline),{prop(k)})]" for k in KINDS)


def board():
    """OK on a film / series: board the map there"""
    t = "String.IsEmpty(ListItem.Property(terminus))"
    acts = [f"ClearProperty(sixdegrees.r{r}.{f},home)" for r in range(1, 9)
            for f in ("dbid", "title", "year", "poster", "dir", "genre", "tmdb", "file", "col")]
    acts += ["SetProperty(sixdegrees.c.dbid,,home)",
             "SetProperty(sixdegrees.c.title,$ESCINFO[ListItem.Label],home)",
             "SetProperty(sixdegrees.c.year,$INFO[ListItem.Property(year)],home)",
             "SetProperty(sixdegrees.c.poster,$ESCINFO[ListItem.Art(poster)],home)",
             "SetProperty(sixdegrees.c.tmdb,$INFO[ListItem.Property(tmdb)],home)",
             "SetProperty(sixdegrees.c.file,$ESCINFO[ListItem.Property(file)],home)",
             "SetProperty(sixdegrees.c.dir,$ESCINFO[ListItem.Property(dir)],home)",
             "SetProperty(sixdegrees.c.genre,$ESCINFO[ListItem.Property(genre)],home)",
             "SetProperty(sixdegrees.c.col,route,home)",
             # the map's own logic stays the film one (kind); media = movies / tvshows picks the helper's data
             "SetProperty(sixdegrees.kind,movies,home)",
             "SetProperty(sixdegrees.media,$INFO[ListItem.Property(kind)],home)",
             "SetProperty(sixdegrees.from,start,home)",
             "SetProperty(sixdegrees.flip,$VAR[Map_FlipNext],home)",
             "ActivateWindow(1160)"]
    out = [f'<onclick condition="{t}">{a}</onclick>' for a in acts]
    # See all: the line's list a page at a time (the Index's grid)
    for k in KINDS:
        for n, (name, q, col, seeall) in enumerate(k[1]):
            if not seeall:
                continue
            c = f"!{t} + {is_line(k, n)}"
            out += [f'<onclick condition="{c}">SetProperty(pp.grid.base,plugin://plugin.video.ppgrid/?{q},home)</onclick>',
                    f'<onclick condition="{c}">SetProperty(pp.grid.title,{name},home)</onclick>',
                    f'<onclick condition="{c}">SetProperty(sd.grid.colour,$VAR[C_{col}],home)</onclick>',
                    f'<onclick condition="{c}">SetProperty(pp.grid.page,1,home)</onclick>',
                    f'<onclick condition="{c}">ActivateWindow(1158)</onclick>']
    return "\n\t\t\t\t".join(out)


def updown():
    out = []
    for k in KINDS:
        last = len(k[1]) - 1
        for n in range(len(k[1])):
            if n == 0:
                out.append(f'<onup condition="{is_line(k, 0)}">{k[5]}</onup>')
            else:
                out.append(f'<onup condition="{is_line(k, n)}">SetProperty({k[2]},{k[3] + n - 1},home)</onup>')
            if n < last:
                out.append(f'<ondown condition="{is_line(k, n)}">SetProperty({k[2]},{k[3] + n + 1},home)</ondown>')
    return "\n\t\t\t\t".join(out)


def item(on):
    zoom = (f'\n\t\t\t\t\t<animation type="Focus" condition="!Skin.HasSetting(sixdegrees.reducemotion)"><effect type="zoom" start="100" end="112" center="{PAD + POSTER_W // 2},{24 + POSTER_H // 2}" time="240" tween="sine" easing="inout"/></animation>'
            f'\n\t\t\t\t\t<animation type="Unfocus" condition="!Skin.HasSetting(sixdegrees.reducemotion)"><effect type="zoom" start="112" end="100" center="{PAD + POSTER_W // 2},{24 + POSTER_H // 2}" time="240" tween="sine" easing="inout"/></animation>') if on else ""
    frame = (f'\n\t\t\t\t\t<control type="image"><left>{PAD - 8}</left><top>16</top><width>{POSTER_W + 16}</width><height>{POSTER_H + 16}</height><texture colordiffuse="$VAR[C_ink]">sd/frame_{POSTER_W + 16}x{POSTER_H + 16}_2x.png</texture><visible>Control.HasFocus(9110)</visible></control>') if on else ""
    return f'''\t\t\t\t<control type="group">{zoom}
\t\t\t\t\t<control type="image"><left>{PAD - 12}</left><top>16</top><width>{POSTER_W + 24}</width><height>{POSTER_H + 40}</height><texture border="40" colordiffuse="$VAR[C_shadow]">sd/shadow_poster.png</texture><visible>String.IsEmpty(ListItem.Property(terminus))</visible></control>
\t\t\t\t\t<control type="image"><left>{PAD}</left><top>24</top><width>{POSTER_W}</width><height>{POSTER_H}</height><texture diffuse="sd/mask_{POSTER_W}x{POSTER_H}_2x.png" colordiffuse="$VAR[C_wash]">common/white.png</texture></control>
\t\t\t\t\t<control type="label"><left>{PAD + 10}</left><top>34</top><width>{POSTER_W - 20}</width><height>{POSTER_H - 20}</height><font>semi_20</font><textcolor>$VAR[C_ink2]</textcolor><wrapmultiline>true</wrapmultiline><label>$INFO[ListItem.Label]</label><visible>String.IsEmpty(ListItem.Property(terminus))</visible></control>
\t\t\t\t\t<control type="image"><left>{PAD}</left><top>24</top><width>{POSTER_W}</width><height>{POSTER_H}</height><aspectratio>stretch</aspectratio><fadetime>150</fadetime><texture background="true" diffuse="sd/mask_{POSTER_W}x{POSTER_H}_2x.png">$INFO[ListItem.Art(gridposter)]</texture><visible>String.IsEmpty(ListItem.Property(terminus))</visible></control>
\t\t\t\t\t<control type="group"><visible>!String.IsEmpty(ListItem.Property(terminus))</visible>
\t\t\t\t\t\t<control type="image"><left>{PAD + POSTER_W // 2 - 17}</left><top>{24 + POSTER_H // 2 - 44}</top><width>34</width><height>34</height><texture colordiffuse="$VAR[C_ink2]">sd/disc_34.png</texture></control>
\t\t\t\t\t\t<control type="label"><left>{PAD}</left><top>{24 + POSTER_H // 2}</top><width>{POSTER_W}</width><height>40</height><align>center</align><font>semi_24</font><textcolor>$VAR[C_ink]</textcolor><label>See all</label></control>
\t\t\t\t\t</control>{frame}
\t\t\t\t</control>'''


def variables():
    out = ['\t<expression name="Home_Is_home">String.IsEqual(' + SECTION + ',home)</expression>',
           '\t<expression name="Home_Is_series">String.IsEqual(' + SECTION + ',tvshows)</expression>',
           '\t<expression name="Home_Is_films">!String.IsEqual(' + SECTION + ',home) + !String.IsEqual(' + SECTION + ',tvshows)</expression>',
           f'\t<expression name="Home_LineLoaded">[{LOADED}] + !Container(9110).IsUpdating</expression>',
           f'\t<expression name="Home_LineFirst">{any_line(lambda L: 0)}</expression>',
           f'\t<expression name="Home_LineLast">{any_line(lambda L: L - 1)}</expression>',
           f'\t<expression name="Home_Next1Last">{any_line(lambda L: L - 2)}</expression>',
           f'\t<expression name="Home_Next2Last">{any_line(lambda L: L - 3)}</expression>',
           '\t<variable name="Home_LinePath">']
    for k in KINDS:
        for n, (name, q, col, seeall) in enumerate(k[1]):
            out.append(f'\t\t<value condition="{is_line(k, n)}">{HELPER}{q}{"&amp;seeall=1" if seeall else ""}&amp;tag=hline&amp;stamp={k[3] + n}</value>')
    out.append('\t</variable>')

    def var(name, pick):
        out.append(f'\t<variable name="{name}">')
        for k in KINDS:
            for n in range(len(k[1])):
                v = pick(k[1], n)
                if v is not None:
                    out.append(f'\t\t<value condition="{is_line(k, n)}">{v}</value>')
        out.append('\t</variable>')
    var("Home_LineName", lambda L, n: L[n][0])
    var("Home_LineCol", lambda L, n: f"$VAR[C_{L[n][2]}]")
    for j in (1, 2):
        var(f"Home_Next{j}Name", lambda L, n, j=j: L[n + j][0] if n + j < len(L) else None)
        var(f"Home_Next{j}Col", lambda L, n, j=j: f"$VAR[C_{L[n + j][2]}]" if n + j < len(L) else None)
    return out


def spine():
    """the spine: above the active station (not on the first line), down to each next station shown, and on past
    the second (unless that one is the last)"""
    segs = [(150, TITLE_Y, "!$EXP[Home_LineFirst]"),
            (TITLE_Y, NEXT_Y[0], "!$EXP[Home_LineLast]"),
            (NEXT_Y[0], NEXT_Y[1], "!$EXP[Home_LineLast] + !$EXP[Home_Next1Last]"),
            (NEXT_Y[1], 1080, "!$EXP[Home_LineLast] + !$EXP[Home_Next1Last] + !$EXP[Home_Next2Last]")]
    return "\n".join(f'\t\t\t<control type="image"><left>{SPINE_X - 3}</left><top>{a}</top><width>6</width><height>{b - a}</height><texture colordiffuse="$VAR[C_l_route]">common/white.png</texture><visible>{c}</visible></control>'
                     for a, b, c in segs)


def next_line(j):
    y = NEXT_Y[j - 1]
    vis = "!$EXP[Home_LineLast]" + (" + !$EXP[Home_Next1Last]" if j == 2 else "")
    fade = '<animation effect="fade" start="100" end="55" time="0" condition="true">Conditional</animation>' if j == 2 else ""
    return f'''\t\t\t<control type="group">
\t\t\t\t<visible>{vis}</visible>
\t\t\t\t<control type="image"><left>{SPINE_X - 12}</left><top>{y - 12}</top><width>24</width><height>24</height><texture colordiffuse="$VAR[C_card]">sd/disc_18.png</texture></control>
\t\t\t\t<control type="group">{fade}
\t\t\t\t<control type="image"><left>{SPINE_X - 12}</left><top>{y - 12}</top><width>24</width><height>24</height><texture colordiffuse="$VAR[Home_Next{j}Col]">sd/ring_18_5.png</texture></control>
\t\t\t\t<control type="label"><left>{SPINE_X + 34}</left><top>{y - 18}</top><width>800</width><height>36</height><aligny>center</aligny><font>semi_24</font><textcolor>$VAR[C_ink3]</textcolor><label>$VAR[Home_Next{j}Name]</label></control>
\t\t\t\t</control>
\t\t\t</control>'''


def lines_include():
    empty = "$EXP[Home_LineLoaded] + Integer.IsEqual(Container(9110).NumItems,0)"
    return f'''\t<include name="Home_Lines">
\t\t<control type="group">
\t\t\t<visible>!$EXP[Home_Is_home]</visible>
\t\t\t<!-- the spine, the active line's station and name, the next two lines' -->
{spine()}
\t\t\t<control type="image"><left>{SPINE_X - 16}</left><top>{TITLE_Y - 16}</top><width>32</width><height>32</height><texture colordiffuse="$VAR[C_card]">sd/disc_26.png</texture></control>
\t\t\t<control type="image"><left>{SPINE_X - 16}</left><top>{TITLE_Y - 16}</top><width>32</width><height>32</height><texture colordiffuse="$VAR[Home_LineCol]">sd/ring_26_7.png</texture></control>
\t\t\t<control type="label"><left>{SPINE_X + 34}</left><top>{TITLE_Y - 22}</top><width>1200</width><height>44</height><aligny>center</aligny><font>xb_28</font><textcolor>$VAR[C_ink]</textcolor><label>$VAR[Home_LineName]</label></control>
{next_line(1)}
{next_line(2)}
\t\t\t<!-- a line with nothing on it (yet) -->
\t\t\t<control type="group">
\t\t\t\t<visible>{empty}</visible>
\t\t\t\t<control type="image"><left>{SPINE_X + 34}</left><top>{LIST_TOP + 24}</top><width>{POSTER_W}</width><height>{POSTER_H}</height><texture diffuse="sd/mask_{POSTER_W}x{POSTER_H}_2x.png" colordiffuse="$VAR[C_wash]">common/white.png</texture></control>
\t\t\t\t<control type="image"><left>{SPINE_X + 34 + POSTER_W // 2 - 13}</left><top>{LIST_TOP + 24 + POSTER_H // 2 - 13}</top><width>26</width><height>26</height><texture colordiffuse="$VAR[C_ink3]">sd/ring_26_7.png</texture></control>
\t\t\t\t<control type="label"><left>{SPINE_X + 34 + POSTER_W + 32}</left><top>{LIST_TOP + 24 + POSTER_H // 2 - 40}</top><width>1200</width><height>44</height><aligny>center</aligny><font>semi_30</font><textcolor>$VAR[C_ink2]</textcolor><label>{EMPTY}</label></control>
\t\t\t\t<control type="label"><left>{SPINE_X + 34 + POSTER_W + 32}</left><top>{LIST_TOP + 24 + POSTER_H // 2 + 8}</top><width>1200</width><height>34</height><aligny>center</aligny><font>reg_22</font><textcolor>$VAR[C_ink3]</textcolor><label>Nothing stops here yet. ▲ ▼ for the other lines</label></control>
\t\t\t</control>
\t\t</control>
\t\t<control type="group" id="9109">
\t\t\t<control type="button" id="9108">
\t\t\t\t<left>{SPINE_X + 20}</left><top>{LIST_TOP}</top><width>10</width><height>10</height>
\t\t\t\t<texturefocus /><texturenofocus />
\t\t\t\t<visible>!$EXP[Home_Is_home] + Integer.IsEqual(Container(9110).NumItems,0)</visible>
\t\t\t\t<onback>{KINDS[0][5]}</onback>
\t\t\t\t<onleft>noop</onleft><onright>noop</onright>
\t\t\t\t{updown()}
\t\t\t</control>
\t\t\t<control type="list" id="9110">
\t\t\t\t<left>{SPINE_X + 20}</left><top>{LIST_TOP}</top><width>{1920 - SPINE_X - 20}</width><height>{POSTER_H + 60}</height>
\t\t\t\t<orientation>horizontal</orientation><scrolltime tween="sine" easing="inout">300</scrolltime>
\t\t\t\t<visible>!$EXP[Home_Is_home]</visible>
\t\t\t\t<onback condition="$EXP[Home_Is_series]">{KINDS[1][5]}</onback>
\t\t\t\t<onback condition="!$EXP[Home_Is_series]">{KINDS[0][5]}</onback>
\t\t\t\t{updown()}
\t\t\t\t<onfocus>SetProperty(sixdegrees.homefocus,9110,home)</onfocus>
\t\t\t\t<oninfo condition="String.IsEmpty(Container(9110).ListItem.Property(terminus))">Action(Info)</oninfo>
\t\t\t\t{board()}
\t\t\t\t<itemlayout width="{ITEM_W}" height="{POSTER_H + 60}">
{item(False)}
\t\t\t\t</itemlayout>
\t\t\t\t<focusedlayout width="{ITEM_W}" height="{POSTER_H + 60}">
{item(True)}
\t\t\t\t</focusedlayout>
\t\t\t\t<content target="videos">$VAR[Home_LinePath]</content>
\t\t\t</control>
\t\t</control>
\t</include>'''


# ---- the tabs ---------------------------------------------------------------------------------------------------
# (id, word, section, text width at xb_26); centred on the screen
TABS = [(9008, "Home", "home", 72), (9001, "Movies", "movies", 85), (9002, "Series", "tvshows", 75)]
TAB_GAP, TAB_Y = 12, 62


def tabs_include():
    total = sum(w + 32 for *_r, w in TABS) + TAB_GAP * (len(TABS) - 1)
    x = 960 - total // 2
    down = ("<ondown condition=\"Integer.IsGreater(Container(9110).NumItems,0)\">9110</ondown>"
            "<ondown condition=\"!Integer.IsGreater(Container(9110).NumItems,0)\">9108</ondown>")
    out = ['\t<include name="Home_Tabs">']
    for i, (cid, word, sec, w) in enumerate(TABS):
        left = TABS[i - 1][0] if i else 9007
        right = TABS[i + 1][0] if i + 1 < len(TABS) else 9005
        on = f"String.IsEqual({SECTION},{sec})" + (f" | String.IsEmpty({SECTION})" if sec == "movies" else "")
        out.append(f'''\t\t<control type="button" id="{cid}">
\t\t\t<left>{x}</left><top>{TAB_Y}</top><width>{w + 32}</width><height>48</height>
\t\t\t<font>xb_26</font><textcolor>clear</textcolor><focusedcolor>clear</focusedcolor><label>{word}</label>
\t\t\t<texturefocus border="24" colordiffuse="$VAR[C_ink]">sd/pill_48.png</texturefocus><texturenofocus />
\t\t\t<onfocus>SetProperty(sixdegrees.section,{sec},home)</onfocus>
\t\t\t<onleft>{left}</onleft><onright>{right}</onright>
\t\t\t{down if sec != "home" else "<ondown>noop</ondown>"}
\t\t</control>
\t\t<control type="label"><left>{x + 16}</left><top>{TAB_Y}</top><width>{w + 12}</width><height>48</height><font>xb_26</font><textcolor>$VAR[C_on_ink]</textcolor><aligny>center</aligny><label>{word}</label><visible>Control.HasFocus({cid})</visible></control>
\t\t<control type="label"><left>{x + 16}</left><top>{TAB_Y}</top><width>{w + 12}</width><height>48</height><font>xb_26</font><textcolor>$VAR[C_ink]</textcolor><aligny>center</aligny><label>{word}</label><visible>!Control.HasFocus({cid}) + [{on}]</visible></control>
\t\t<control type="label"><left>{x + 16}</left><top>{TAB_Y}</top><width>{w + 12}</width><height>48</height><font>semi_26</font><textcolor>$VAR[C_ink2]</textcolor><aligny>center</aligny><label>{word}</label><visible>!Control.HasFocus({cid}) + ![{on}]</visible></control>
\t\t<control type="image"><left>{x + 16}</left><top>116</top><width>{w}</width><height>6</height><texture border="3,0,3,0" colordiffuse="$VAR[C_ink]">sd/line_h6.png</texture><visible>{on}</visible></control>''')
        x += w + 32 + TAB_GAP
    out.append('\t</include>')
    return "\n".join(out)


# ---- Home's page, for now ---------------------------------------------------------------------------------------
def home_page():
    """'Home is where the heart is...': a station still being built. A dashed line runs in from the left to a
    station that pulses, with a construction sign; the line beyond it is only pencilled in."""
    cy, cx = 640, 960
    dashes = []
    for i, x in enumerate(range(260, cx - 40, 56)):
        dashes.append(f'\t\t\t<control type="image"><left>{x}</left><top>{cy - 3}</top><width>36</width><height>6</height><texture border="3,0,3,0" colordiffuse="$VAR[C_l_route]">sd/line_h6.png</texture></control>')
    pencil = []
    for x in range(cx + 56, 1700, 56):
        pencil.append(f'\t\t\t<control type="image"><left>{x}</left><top>{cy - 2}</top><width>20</width><height>4</height><texture colordiffuse="$VAR[C_hair_strong]">common/white.png</texture></control>')
    # stations already open along the way (small) and the one being built (pulsing)
    stops = []
    for x, name in ((330, "Movies"), (610, "Series")):
        stops.append(f'''\t\t\t<control type="image"><left>{x - 12}</left><top>{cy - 12}</top><width>24</width><height>24</height><texture colordiffuse="$VAR[C_card]">sd/disc_18.png</texture></control>
\t\t\t<control type="image"><left>{x - 12}</left><top>{cy - 12}</top><width>24</width><height>24</height><texture colordiffuse="$VAR[C_l_route]">sd/ring_18_5.png</texture></control>
\t\t\t<control type="label"><left>{x - 150}</left><top>{cy + 24}</top><width>300</width><height>30</height><align>center</align><font>caps_18</font><textcolor>$VAR[C_ink3]</textcolor><label>{name}</label></control>''')
    return f'''\t<include name="Home_HomePage">
\t\t<control type="group">
\t\t\t<visible>$EXP[Home_Is_home]</visible>
\t\t\t<animation type="Visible" condition="!Skin.HasSetting(sixdegrees.reducemotion)"><effect type="fade" start="0" end="100" time="300"/><effect type="slide" start="0,24" end="0,0" time="400" tween="cubic" easing="out"/></animation>
\t\t\t<control type="label"><left>0</left><top>300</top><width>1920</width><height>84</height><align>center</align><aligny>center</aligny><font>disp_60</font><textcolor>$VAR[C_ink]</textcolor><label>Home is where the heart is...</label></control>
\t\t\t<control type="label"><left>0</left><top>388</top><width>1920</width><height>40</height><align>center</align><aligny>center</aligny><font>reg_24</font><textcolor>$VAR[C_ink2]</textcolor><label>Still working on this part</label></control>
\t\t\t<!-- the line so far: a dashed track up to the new station, pencilled in beyond it -->
{chr(10).join(dashes)}
{chr(10).join(pencil)}
{chr(10).join(stops)}
\t\t\t<!-- the station under construction: a ring that breathes, and a hazard-striped sign -->
\t\t\t<control type="image"><left>{cx - 30}</left><top>{cy - 30}</top><width>60</width><height>60</height><texture colordiffuse="$VAR[C_l_dir]">sd/disc_34.png</texture>
\t\t\t\t<animation type="Conditional" condition="!Skin.HasSetting(sixdegrees.reducemotion)" loop="true" reversible="false"><effect type="zoom" start="60" end="160" center="{cx},{cy}" time="1800" tween="sine" easing="out"/><effect type="fade" start="45" end="0" time="1800"/></animation>
\t\t\t</control>
\t\t\t<control type="image"><left>{cx - 17}</left><top>{cy - 17}</top><width>34</width><height>34</height><texture colordiffuse="$VAR[C_card]">sd/disc_34.png</texture></control>
\t\t\t<control type="image"><left>{cx - 17}</left><top>{cy - 17}</top><width>34</width><height>34</height><texture colordiffuse="$VAR[C_l_dir]">sd/ring_34_8.png</texture></control>
\t\t\t<control type="label"><left>{cx - 300}</left><top>{cy + 34}</top><width>600</width><height>34</height><align>center</align><font>capsxb_22</font><textcolor>$VAR[C_l_dir]</textcolor><label>Next stop: Home</label></control>
\t\t\t<control type="label"><left>{cx - 400}</left><top>{cy + 72}</top><width>800</width><height>30</height><align>center</align><font>reg_20</font><textcolor>$VAR[C_ink3]</textcolor><label>Continue watching, quick actions and a few surprises are on their way.</label></control>
\t\t\t<control type="label"><left>0</left><top>960</top><width>1920</width><height>30</height><align>center</align><font>caps_18</font><textcolor>$VAR[C_ink3]</textcolor><label>Meanwhile, the Movies and Series lines are running</label></control>
\t\t</control>
\t</include>'''


# ---- the preview's mini map -------------------------------------------------------------------------------------
# Inside Home_Preview's group (top 40). Moved down so its last box sits as far from the bottom as the clock from
# the top, and right so the boxes end under the clock's right edge. No dots: a box at each line's end with its count.
DX, DY = 53, 121
BOX_W, BOX_H = 46, 34
MM = [  # (list, colour, direction, line left, line right, line centre y, curve image, label row y, label align)
    (9211, "l_dir", "up", 1001, 1316, 610, ("mm_up", 1302, 604, 54, 52), 642, "left"),
    (9212, "l_lead", "right", 1427, 1803, 698, None, 630, "right"),
    (9214, "l_co", "left", 1001, 1282, 768, ("mm_left", 1268, 738, 70, 36), 800, "left"),
    (9213, "l_yg", "down", 1442, 1803, 832, ("mm_down", 1404, 790, 56, 48), 764, "right"),
]


def minimap():
    out = ['\t<include name="Home_MiniMap">',
           '\t\t<control type="group">',
           '\t\t\t<description>mini map</description>',
           '\t\t\t<visible>$EXP[Home_PvReady] + $EXP[Home_PvIsSelected]</visible>',
           f'\t\t\t<animation type="Visible" condition="!Skin.HasSetting(sixdegrees.reducemotion)"><effect type="fade" start="0" end="100" time="260"/><effect type="zoom" start="94" end="100" center="{1380 + DX},{723 + DY}" time="260" tween="cubic" easing="out"/></animation>',
           '\t\t\t<animation type="Hidden" condition="!Skin.HasSetting(sixdegrees.reducemotion)"><effect type="fade" start="100" end="0" time="160"/></animation>']
    for cid, col, d, x0, x1, cy, curve, ly, align in MM:
        c = f"$VAR[C_{col}]"
        bx = x0 if d in ("up", "left") else x1 - BOX_W
        out.append(f'\t\t\t<control type="group"><visible>Integer.IsGreater(Container({cid}).NumItems,0)</visible>')
        if curve:
            img, cxl, cyt, cw, ch = curve
            out.append(f'\t\t\t\t<control type="image"><left>{cxl + DX}</left><top>{cyt + DY}</top><width>{cw}</width><height>{ch}</height><texture colordiffuse="{c}">sd/{img}.png</texture></control>')
        out.append(f'\t\t\t\t<control type="image"><left>{x0 + DX}</left><top>{cy - 3 + DY}</top><width>{x1 - x0}</width><height>6</height><texture border="3,0,3,0" colordiffuse="{c}">sd/line_h6.png</texture></control>')
        out.append(f'\t\t\t\t<control type="image"><left>{bx + DX}</left><top>{cy - BOX_H // 2 + DY}</top><width>{BOX_W}</width><height>{BOX_H}</height><texture colordiffuse="$VAR[C_ground]">sd/box_46x34_fill.png</texture></control>')
        out.append(f'\t\t\t\t<control type="image"><left>{bx + DX}</left><top>{cy - BOX_H // 2 + DY}</top><width>{BOX_W}</width><height>{BOX_H}</height><texture colordiffuse="{c}">sd/box_46x34_o3.png</texture></control>')
        out.append(f'\t\t\t\t<control type="label"><left>{bx + DX}</left><top>{cy - BOX_H // 2 + DY + 1}</top><width>{BOX_W}</width><height>{BOX_H}</height><align>center</align><aligny>center</aligny><font>xb_16</font><textcolor>$VAR[C_ink]</textcolor><label>$INFO[Container({cid}).NumItems]</label></control>')
        if align == "left":
            gx, gw = x0 + DX, 840
        else:   # right-aligned names end with the box (the clock's right edge)
            gx, gw = x1 + DX - 840, 840
        out.append(f'\t\t\t\t<control type="grouplist"><left>{gx}</left><top>{ly + DY}</top><width>{gw}</width><height>36</height><orientation>horizontal</orientation><align>{align}</align><itemgap>0</itemgap><usecontrolcoords>true</usecontrolcoords>'
                   f'<control type="image"><left>0</left><top>2</top><width>32</width><height>32</height><texture colordiffuse="{c}">sd/badge_34_{d}.png</texture></control>'
                   f'<control type="label"><left>10</left><width max="640">auto</width><height>36</height><font>caps_18</font><textcolor>{c}</textcolor><label>$VAR[Home_PvName_{d}]</label></control></control>')
        out.append('\t\t\t</control>')
    # the centre card
    cx, cy = 1321 + DX, 639 + DY
    out += [f'\t\t\t<control type="image"><left>{cx}</left><top>{cy}</top><width>118</width><height>168</height><texture colordiffuse="$VAR[C_ground]">sd/ring_118x168_fill_2x.png</texture></control>',
            f'\t\t\t<control type="image"><left>{cx}</left><top>{cy}</top><width>118</width><height>168</height><texture colordiffuse="$VAR[C_ink]">sd/ring_118x168_2x.png</texture></control>',
            f'\t\t\t<control type="image"><left>{cx + 9}</left><top>{cy + 9}</top><width>100</width><height>150</height><texture diffuse="sd/mask_100x150_2x.png" colordiffuse="$VAR[C_wash]">common/white.png</texture></control>',
            f'\t\t\t<control type="image"><left>{cx + 9}</left><top>{cy + 9}</top><width>100</width><height>150</height><aspectratio>scale</aspectratio><fadetime>150</fadetime><texture background="true" diffuse="sd/mask_100x150_2x.png">$INFO[Window(Home).Property(sixdegrees.pv.poster)]</texture></control>',
            '\t\t</control>', '\t</include>']
    return "\n".join(out)


def build():
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<!-- GENERATED by tools/make_sd_home.py - edit that script, not this file. Home\'s lines, tabs, Home page and mini map (see the script). -->',
           '<includes>']
    out += variables()
    out += [lines_include(), tabs_include(), home_page(), minimap(), '</includes>']
    return "\n".join(out) + "\n"


TIMERS = OUT.parent / "Timers.xml"
BEGIN, END = "\t<!-- BEGIN make_sd_home.py -->\n", "\t<!-- END make_sd_home.py -->\n"


def timers():
    """a loaded line holds the focus: its films (9110), or button 9108 when it has none ($EXP doesn't work here)"""
    loaded = f"[{LOADED}] + !Container(9110).IsUpdating"
    lines = f"!String.IsEqual({SECTION},home)"
    free = "[String.IsEmpty(System.CurrentControlID) | Control.HasFocus(9108) | Control.HasFocus(9110)]"
    return (BEGIN + f"""\t<!-- Six Degrees Home lines (tools/make_sd_home.py): the loaded line keeps the focus -->
\t<timer>
\t\t<name>sd_hline_focus</name>
\t\t<start reset="true">Window.IsActive(home) + {lines} + {loaded} + Integer.IsGreater(Container(9110).NumItems,0) + {free} + !Control.HasFocus(9110)</start>
\t\t<onstart>SetFocus(9110)</onstart>
\t\t<stop>true</stop>
\t</timer>
\t<timer>
\t\t<name>sd_hline_empty</name>
\t\t<start reset="true">Window.IsActive(home) + {lines} + {loaded} + Integer.IsEqual(Container(9110).NumItems,0) + {free} + !Control.HasFocus(9108)</start>
\t\t<onstart>SetFocus(9108)</onstart>
\t\t<stop>true</stop>
\t</timer>
""" + END)


if __name__ == "__main__":
    OUT.write_text(build())
    t = TIMERS.read_text()
    if BEGIN in t:
        t = t[:t.index(BEGIN)] + t[t.index(END) + len(END):]
    TIMERS.write_text(t.replace("</timers>", timers() + "</timers>"))
    print("wrote", OUT.name, "and the Home timers")
