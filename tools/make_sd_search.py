#!/usr/bin/env python3
"""Six Degrees Custom's Search: skin.sixdegrees.custom/1080i/Custom_1150_Search.xml + Includes_Search.xml

Someone opening Search has a title in mind, so the page is the query and what matches it:

    Search                                                          2:22 PM
    dune                                       (the edit field, large; the keyboard opens on arrival)
    ─────────────────────────────────────────────────────────────────────
    Best match   Newest   Most popular   Highest rated        (sorts both rows)
    Movies 20                                  Dune  ·  2021  ·  Denis Villeneuve  ·  ★ 7.8
    [poster] [poster] [poster] ...
     Dune      Dune      Dune: Part Two        (every poster's title and year: same names tell apart)
     2021      1984      2024
    Series 8
    [poster] ...

Both rows come from the grid helper's sd_search (TMDb's matches for films / series, best match first, as POV items).
The query reaches it URL-encoded: script.skinvariables' encoder (list 9095) writes SixDegrees.Search.Encoded.
Sorting is the rows' own (Kodi sorts the loaded items): best match keeps TMDb's order, Newest by year, Most popular
by votes, Highest rated by rating. Down from the query goes to the first row with results; the sort row is one Up
from Movies. OK on a title opens its station page. Back from a row returns to the query.

Ids: 9099 opens the keyboard on arrival, 9001 the query, 9095 the encoder, 9105 the sort row (9106-9109),
9101 Movies, 9102 Series.  Run from the repo root:  python3 tools/make_sd_search.py  (then tools/make_sd_4k.py)
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "skin.sixdegrees.custom/1080i"
LEFT, WIDTH = 64, 1792
PW, PH, GAP = 140, 210, 24            # posters 2:3
ITEM_W, TOP_PAD, CAP = PW + GAP, 24, 70
ITEM_H = TOP_PAD + PH + CAP
QUERY_Y, QUERY_H = 112, 96
RULE_Y = QUERY_Y + QUERY_H + 6
SORT_Y = RULE_Y + 18
ROWS = [  # (id, name, media, header y)
    (9101, "Movies", "movies", 310),
    (9102, "Series", "tvshows", 662),
]
LIST_DY = 34                          # the list under its header
SORTS = [  # (property value, label, Kodi sortby, sortorder)
    ("", "Best match", "playlist", "ascending"),
    ("year", "Newest", "year", "descending"),
    ("votes", "Most popular", "votes", "descending"),
    ("rating", "Highest rated", "rating", "descending"),
]
SORT0 = 9106
QUERY = "Control.GetLabel(9001).index(1)"
HAS_QUERY = f"!String.IsEmpty({QUERY})"
ENC = "Window(Home).Property(SixDegrees.Search.Encoded)"
SORT_PROP = "Window(Home).Property(sd.search.sort)"


def C(name):
    return f"$VAR[C_{name}]"


def has(cid):
    return f"Integer.IsGreater(Container({cid}).NumItems,0)"


def down_from_query():
    return (f'<ondown condition="{has(9101)}">9101</ondown>'
            f'<ondown condition="!{has(9101)} + {has(9102)}">9102</ondown>')


def item(cid, on):
    cx, cy = PW // 2, TOP_PAD + PH // 2
    zoom = (f'<animation type="Focus" condition="!Skin.HasSetting(sixdegrees.reducemotion)"><effect type="zoom" start="100" end="108" center="{cx},{cy}" time="200" tween="cubic" easing="out"/></animation>'
            f'<animation type="Unfocus" condition="!Skin.HasSetting(sixdegrees.reducemotion)"><effect type="zoom" start="108" end="100" center="{cx},{cy}" time="160" tween="cubic" easing="out"/></animation>') if on else ""
    frame = (f'\n\t\t\t\t\t<control type="image"><left>-8</left><top>{TOP_PAD - 8}</top><width>{PW + 16}</width><height>{PH + 16}</height><texture colordiffuse="{C("ink")}">sd/tile_o4_{PW + 16}x{PH + 16}_2x.png</texture><visible>Control.HasFocus({cid})</visible></control>') if on else ""
    shadow = (f'\n\t\t\t\t\t<control type="image"><left>-12</left><top>{TOP_PAD - 8}</top><width>{PW + 24}</width><height>{PH + 40}</height><texture border="40" colordiffuse="{C("shadow")}">sd/shadow_poster.png</texture><visible>Control.HasFocus({cid})</visible></control>') if on else ""
    mask = f"sd/tile_fill_{PW}x{PH}_2x.png"
    ink, ink2 = (C("ink"), C("ink2")) if on else (C("ink2"), C("ink3"))
    return f'''\t\t\t\t<control type="group">
\t\t\t\t\t<left>{GAP // 2}</left>{zoom}{shadow}
\t\t\t\t\t<control type="image"><left>0</left><top>{TOP_PAD}</top><width>{PW}</width><height>{PH}</height><texture diffuse="{mask}" colordiffuse="{C("wash")}">common/white.png</texture></control>
\t\t\t\t\t<control type="label"><left>10</left><top>{TOP_PAD + 10}</top><width>{PW - 20}</width><height>{PH - 20}</height><font>semi_20</font><textcolor>{C("ink2")}</textcolor><wrapmultiline>true</wrapmultiline><label>$INFO[ListItem.Label]</label></control>
\t\t\t\t\t<control type="image"><left>0</left><top>{TOP_PAD}</top><width>{PW}</width><height>{PH}</height><aspectratio>scale</aspectratio><fadetime>120</fadetime><texture background="true" diffuse="{mask}">$VAR[Search_Art]</texture></control>{frame}
\t\t\t\t</control>
\t\t\t\t<control type="label"><left>{GAP // 2}</left><top>{TOP_PAD + PH + 20}</top><width>{PW}</width><height>26</height><font>semi_18</font><textcolor>{ink}</textcolor><scroll>{"true" if on else "false"}</scroll><label>$INFO[ListItem.Label]</label></control>
\t\t\t\t<control type="label"><left>{GAP // 2}</left><top>{TOP_PAD + PH + 46}</top><width>{PW}</width><height>22</height><font>semi_18</font><textcolor>{ink2}</textcolor><label>$INFO[ListItem.Year]</label></control>'''


def row(cid, name, media, y):
    ly = y + LIST_DY
    nav = ("<onup>9105</onup>" if cid == 9101 else
           f'<onup condition="{has(9101)}">9101</onup><onup condition="!{has(9101)}">9105</onup>')
    nav += (f'<ondown condition="{has(9102)}">9102</ondown><ondown condition="!{has(9102)}">noop</ondown>' if cid == 9101 else "<ondown>noop</ondown>")
    detail = (f"$INFO[Container({cid}).ListItem.Label]$INFO[Container({cid}).ListItem.Year,  ·  ,]"
              f"$INFO[Container({cid}).ListItem.Director,  ·  ,]$INFO[Container({cid}).ListItem.Rating,  ·  ★ ,]")
    noun = "movies" if media == "movies" else "series"
    return f'''\t\t<!-- {name} -->
\t\t<control type="grouplist">
\t\t\t<left>{LEFT}</left><top>{y}</top><width>900</width><height>36</height>
\t\t\t<orientation>horizontal</orientation><itemgap>12</itemgap><usecontrolcoords>true</usecontrolcoords>
\t\t\t<control type="label"><width>auto</width><height>36</height><aligny>center</aligny><font>xb_28</font><textcolor>{C("ink")}</textcolor><label>{name}</label></control>
\t\t\t<control type="label"><top>2</top><width>auto</width><height>36</height><aligny>center</aligny><font>semi_24</font><textcolor>{C("ink2")}</textcolor><label>$INFO[Container({cid}).NumItems]</label><visible>{has(cid)}</visible></control>
\t\t</control>
\t\t<control type="label">
\t\t\t<left>{LEFT + 900}</left><top>{y}</top><width>{WIDTH - 900}</width><height>36</height><align>right</align><aligny>center</aligny>
\t\t\t<font>semi_24</font><textcolor>{C("ink2")}</textcolor><label>{detail}</label><visible>Control.HasFocus({cid})</visible>
\t\t</control>
\t\t<control type="label">
\t\t\t<left>{LEFT}</left><top>{ly + TOP_PAD + 60}</top><width>{WIDTH}</width><height>40</height><font>reg_22</font><textcolor>{C("ink3")}</textcolor>
\t\t\t<label>Searching…</label><visible>Container({cid}).IsUpdating + !{has(cid)}</visible>
\t\t</control>
\t\t<control type="label">
\t\t\t<left>{LEFT}</left><top>{ly + TOP_PAD + 60}</top><width>{WIDTH}</width><height>40</height><font>reg_22</font><textcolor>{C("ink3")}</textcolor>
\t\t\t<label>No {noun} called “$INFO[{QUERY}]”</label><visible>!Container({cid}).IsUpdating + !{has(cid)} + !String.IsEmpty({ENC})</visible>
\t\t</control>
\t\t<control type="list" id="{cid}">
\t\t\t<left>{LEFT - GAP // 2}</left><top>{ly}</top><width>{WIDTH + GAP}</width><height>{ITEM_H}</height>
\t\t\t<orientation>horizontal</orientation><scrolltime tween="cubic" easing="out">240</scrolltime>
\t\t\t{nav}
\t\t\t<onleft>noop</onleft>
\t\t\t<onback>9001</onback>
\t\t\t<onclick>Action(Info)</onclick>
\t\t\t<itemlayout width="{ITEM_W}" height="{ITEM_H}">
{item(cid, False)}
\t\t\t</itemlayout>
\t\t\t<focusedlayout width="{ITEM_W}" height="{ITEM_H}">
{item(cid, True)}
\t\t\t</focusedlayout>
\t\t\t<content target="videos" sortby="$VAR[Search_SortBy]" sortorder="$VAR[Search_SortOrder]">$VAR[Search_Path_{media}]</content>
\t\t</control>'''


def sort_row():
    buttons = []
    for n, (val, label, _by, _order) in enumerate(SORTS):
        buttons.append(f'''\t\t\t<control type="button" id="{SORT0 + n}">
\t\t\t\t<width>auto</width><height>44</height><textoffsetx>0</textoffsetx>
\t\t\t\t<font>semi_24</font><align>left</align><aligny>center</aligny>
\t\t\t\t<textcolor>$VAR[Search_SortInk{n}]</textcolor><focusedcolor>{C("ink")}</focusedcolor>
\t\t\t\t<texturefocus border="0,0,0,4" colordiffuse="{C("ink")}">sd/tab_line.png</texturefocus>
\t\t\t\t<texturenofocus border="0,0,0,4" colordiffuse="$VAR[Search_SortLine{n}]">sd/tab_line.png</texturenofocus>
\t\t\t\t<label>{label}</label>
\t\t\t\t<onclick>{"ClearProperty(sd.search.sort,home)" if not val else f"SetProperty(sd.search.sort,{val},home)"}</onclick>
\t\t\t\t<onup>9001</onup>
\t\t\t\t{down_from_query()}
\t\t\t</control>''')
    return f'''\t\t<!-- sort: both rows (Kodi sorts the loaded titles) -->
\t\t<control type="grouplist" id="9105">
\t\t\t<left>{LEFT}</left><top>{SORT_Y}</top><width>{WIDTH}</width><height>44</height>
\t\t\t<orientation>horizontal</orientation><itemgap>40</itemgap><usecontrolwidth>true</usecontrolwidth>
\t\t\t<visible>{HAS_QUERY}</visible>
{chr(10).join(buttons)}
\t\t</control>'''


def window():
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- GENERATED by tools/make_sd_search.py - edit that script, not this file. Search: the query, then Movies and
     Series, each title with its year (see the script). -->
<window type="window" id="1150">
	<defaultcontrol always="true">9099</defaultcontrol>
	<onload>ClearProperty(sd.search.sort,home)</onload>
	<onunload>ClearProperty(SixDegrees.Search.Encoded,home)</onunload>
	<backgroundcolor>$VAR[C_ground]</backgroundcolor>
	<include>Anim_WindowOpenClose</include>
	<controls>
		<!-- opens the keyboard on arrival (focus lands here; Select on the field opens it); with a query, the field -->
		<control type="button" id="9099">
			<left>-100</left><top>-100</top><width>1</width><height>1</height>
			<texturefocus/>
			<onfocus>SetFocus(9001)</onfocus>
			<onfocus condition="!{HAS_QUERY}">Action(Select)</onfocus>
			<visible allowhiddenfocus="true">false</visible>
		</control>
		<include>SD_Background</include>
		<include>Search_Encoder</include>
		<control type="label"><left>{LEFT}</left><top>64</top><width>600</width><height>48</height><aligny>center</aligny><font>semi_26</font><textcolor>{C("ink2")}</textcolor><label>Search</label></control>
		<control type="label"><left>1500</left><top>64</top><width>356</width><height>48</height><font>xb_30</font><textcolor>{C("ink")}</textcolor><align>right</align><label>$INFO[System.Time]</label></control>
		<control type="edit" id="9001">
			<left>{LEFT}</left><top>{QUERY_Y}</top><width>{WIDTH}</width><height>{QUERY_H}</height>
			<font>disp_76</font><textcolor>{C("ink")}</textcolor><focusedcolor>{C("ink")}</focusedcolor><disabledcolor>{C("ink2")}</disabledcolor>
			<textoffsetx>0</textoffsetx><aligny>center</aligny>
			<label></label><hinttext>A film or a series</hinttext>
			<texturefocus /><texturenofocus />
			<onup>noop</onup><onleft>noop</onleft><onright>noop</onright>
			{down_from_query()}
		</control>
		<control type="image"><left>{LEFT}</left><top>{RULE_Y}</top><width>{WIDTH}</width><height>2</height><texture colordiffuse="{C("hair_strong")}">common/white.png</texture></control>
		<control type="image"><left>{LEFT}</left><top>{RULE_Y - 1}</top><width>{WIDTH}</width><height>4</height><texture colordiffuse="{C("ink")}">common/white.png</texture><visible>Control.HasFocus(9001)</visible></control>
		<control type="label">
			<left>{LEFT}</left><top>{SORT_Y + 4}</top><width>{WIDTH}</width><height>40</height><font>reg_22</font><textcolor>{C("ink3")}</textcolor>
			<label>Type the name of a film or a series. OK opens the keyboard.</label><visible>!{HAS_QUERY}</visible>
		</control>
{sort_row()}
		<control type="group">
			<visible>{HAS_QUERY}</visible>
{chr(10).join(row(*r) for r in ROWS)}
		</control>
	</controls>
</window>
'''


def includes():
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<!-- GENERATED by tools/make_sd_search.py - edit that script, not this file. -->',
           '<includes>',
           '\t<!-- the query, URL-encoded for the helper: script.skinvariables writes SixDegrees.Search.Encoded whenever it',
           '\t     changes (a JSON string literal; the helper drops the quotes). The list must stay visible: hidden ones never load -->',
           '\t<include name="Search_Encoder">',
           '\t\t<control type="list" id="9095">',
           '\t\t\t<left>0</left><top>0</top><width>1</width><height>1</height>',
           '\t\t\t<itemlayout width="1" height="1"/><focusedlayout width="1" height="1"/>',
           f'\t\t\t<content>plugin://script.skinvariables/?info=get_encoded_string&amp;unencoded_paths=true&amp;esc=%25&amp;window_prop=SixDegrees.Search.Encoded&amp;window_id=home&amp;&amp;$ESCINFO[{QUERY}]</content>',
           '\t\t</control>',
           '\t</include>',
           '\t<variable name="Search_Art">',
           '\t\t<value condition="!String.IsEmpty(ListItem.Art(gridposter))">$INFO[ListItem.Art(gridposter)]</value>',
           '\t\t<value>$INFO[ListItem.Art(poster)]</value>',
           '\t</variable>']
    for cid, name, media, y in ROWS:
        out += [f'\t<variable name="Search_Path_{media}">',
                f'\t\t<value condition="{HAS_QUERY} + !String.IsEmpty({ENC})">plugin://plugin.video.ppgrid/?mode=sd_search&amp;media={media}&amp;query=$INFO[{ENC}]</value>',
                '\t</variable>']
    for key, var in (("by", 2), ("order", 3)):
        out.append(f'\t<variable name="Search_Sort{key.title()}">')
        for s in SORTS[1:]:
            out.append(f'\t\t<value condition="String.IsEqual({SORT_PROP},{s[0]})">{s[var]}</value>')
        out += [f'\t\t<value>{SORTS[0][var]}</value>', '\t</variable>']
    for n, (val, *_r) in enumerate(SORTS):
        sel = f"String.IsEqual({SORT_PROP},{val})" if val else f"String.IsEmpty({SORT_PROP})"
        out += [f'\t<variable name="Search_SortInk{n}">', f'\t\t<value condition="{sel}">{C("ink")}</value>',
                f'\t\t<value>{C("ink2")}</value>', '\t</variable>',
                f'\t<variable name="Search_SortLine{n}">', f'\t\t<value condition="{sel}">{C("l_lead")}</value>',
                '\t\t<value>00FFFFFF</value>', '\t</variable>']
    out.append('</includes>')
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    (OUT / "Custom_1150_Search.xml").write_text(window())
    (OUT / "Includes_Search.xml").write_text(includes())
    print("wrote Custom_1150_Search.xml and Includes_Search.xml")
