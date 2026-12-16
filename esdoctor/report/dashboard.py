"""Offline report overview. Navigation is progressive enhancement over ordinary links."""
import html
import math

from ..i18n import T
from ..model import Severity
from ..util import fmt_bytes

LEVELS = ((Severity.CRITICAL, 'c'), (Severity.WARNING, 'w'), (Severity.INFO, 'i'), (Severity.OK, 'o'))


def e(value):
    return html.escape(str(value))


def label(key):
    return e(T(key))


def _card(title, side=''):
    return "<section class='panel'><div class='phead'><h2>%s</h2>%s</div>" % (label(title), side)


def _link(target, key):
    return "<a class='more' href='#%s'>%s ↗</a>" % (target, label(key))


def _distribution(result):
    total = sum(result.counts.values())
    arcs, items = [], []
    offset = 0
    for level, css in LEVELS:
        count = result.counts[level]
        if count:
            pct = 100.0 * count / total
            arcs.append("<circle class='%s' cx='60' cy='60' r='51' pathLength='100' "
                        "stroke-dasharray='%.6f 100' stroke-dashoffset='%.6f'/>" % (css, pct, -offset))
            offset += pct
        body = "<i class='dot %s'></i>%s<b>%d</b>" % (css, e(Severity.label(level)), count)
        if count and not (level == Severity.OK and result.hidden_ok):
            items.append("<a href='#filters' data-show='%s'>%s</a>" % (level, body))
        else:
            items.append("<span>%s</span>" % body)
    return (_card('dashboard.distribution') + "<div class='breakdown'><div class='ring'>"
            "<svg viewBox='0 0 120 120' aria-hidden='true' fill='none' stroke-width='14'>"
            "<circle cx='60' cy='60' r='51' stroke='#ecf1f6'/>%s</svg>"
            "<strong>%d</strong>%s</div><div class='key'>%s</div></div>%s</section>" %
            (''.join(arcs), total, label('dashboard.findings'), ''.join(items),
             "<small>%s</small>" % label('dashboard.hidden') if result.hidden_ok else ''))


def _first(result):
    acts = result.priority()
    if not acts:
        return _card('dashboard.issues', _link('scope', 'dashboard.overview')) + '<p>%s</p></section>' % label('dashboard.noact')
    parts = [_card('dashboard.issues', _link('priority', 'dashboard.all'))]
    for fd, _ in acts[:3]:
        css = 'c' if fd.severity == Severity.CRITICAL else 'w'
        parts.append("<a class='issue' href='#%s' data-jump='%s'><span class='tag %s'>%s</span>"
                     "<span>%s</span><b>›</b></a>" %
                     (e(fd.id), e(fd.id), css, e(Severity.label(fd.severity)), e(fd.title)))
    return ''.join(parts) + '</section>'


def _capacity(fd):
    chart = fd.chart
    if not chart or not all(math.isfinite(chart[k]) for k in ('rate', 'head', 'share', 'days', 'window')):
        return ''
    pct = min(100.0, max(0.0, chart['share'] * 100))
    return (_card('dashboard.capacity', "<span class='est'>%s</span>" % label('dashboard.estimate')) +
            "<div class='forecast'><strong>%s</strong><span>%s</span></div>"
            "<small>%s</small><div class='meter'><i style='width:%.3f%%'></i></div>"
            "<div class='contrib'><span>%s</span><b>%.1f%%</b></div>"
            "<p>%s</p><a class='more' href='#COST-004' data-jump='COST-004'>%s ↗</a></section>" %
            (label('dashboard.days') % chart['days'],
             label('dashboard.distance') % (e(', '.join(chart['tiers'])), e(fmt_bytes(chart['head']))),
             label('dashboard.capacityNote'), pct, e(chart['name']), pct,
             label('dashboard.projection') % (chart['window'], e(fmt_bytes(chart['rate']))), label('dashboard.basis')))


def _areas(result):
    areas = sorted(result.area_summary(), key=lambda a: (-a['critical'], -a['warning']))
    peak = max([a['critical'] + a['warning'] for a in areas] + [1])
    parts = [_card('dashboard.areas', _link('areas', 'dashboard.all'))]
    for a in areas:
        c, w = a['critical'], a['warning']
        h = ("<span>%s</span><span class='meter'><i class='c' style='width:%.3f%%'></i>"
             "<i class='w' style='width:%.3f%%'></i></span><b>%s</b>" %
             (e(a['area']), c * 100.0 / peak, w * 100.0 / peak,
              c + w if a['status_id'] not in ('none', 'partial') else '–'))
        if c + w:
            alt = "%s · %s %d · %s %d" % (a['area'], Severity.label('CRITICAL'), c, Severity.label('WARNING'), w)
            parts.append("<a class='area' href='#filters' data-show='act' data-group='%s' aria-label='%s'>%s</a>"
                         % (e(a['area_id']), e(alt), h))
        else:
            parts.append("<div class='area'>%s</div>" % h)
    return ''.join(parts) + '</section>'


def _nodes(result, facts):
    tabs, plots = [], []
    for metric, title in [('disk_pct_num', label('dashboard.disk')), ('cpu_pct_num', 'CPU'),
                          ('mem_pressure_num', label('dashboard.pressure'))]:
        rows = [(n[metric], i) for i, n in enumerate(facts['nodes'])
                if isinstance(n.get(metric), (int, float)) and math.isfinite(n[metric]) and 0 <= n[metric] <= 100]
        if not rows:
            continue
        selected = not tabs
        tabs.append("<button type='button' aria-controls='%s' aria-pressed='%s'>%s</button>" %
                    (metric, 'true' if selected else 'false', title))
        plots.append("<div class='plot' id='%s'%s><small>%s</small>" %
                     (metric, '' if selected else ' hidden', label('dashboard.nodeHint') % min(5, len(rows))))
        marked = False
        for v, i in sorted(rows, key=lambda pair: -pair[0])[:5]:
            n = facts['nodes'][i]
            mark = ''
            if metric == 'disk_pct_num' and n['is_data'] and n['disk_low'] is not None:
                high = result.ctx.watermark_used_pct('high', result.ctx.nodes[i].disk_path_total)
                if high is not None and 0 <= high <= 100:
                    mark = "<em style='left:%.3f%%' title='high %.1f%%' aria-label='high %.1f%%'></em>" % (high, high, high)
                    marked = True
            plots.append("<a class='measure' href='#node-%d'><span title='%s'>%s</span><small>%s</small>"
                         "<span class='meter'><i style='width:%.3f%%'></i>%s</span><b>%.1f%%</b></a>"
                         % (i, e(n['name']), e(n['name']), e(n['tier'] or '–'), v, mark, v))
        if marked:
            plots.append("<small class='note'>%s</small>" % label('dashboard.mark'))
        plots.append('</div>')
    if not tabs:
        return ''
    return (_card('dashboard.resources', "<div class='switch'>%s</div>" % ''.join(tabs)) +
            ''.join(plots) + '</section>')


def render(result, facts):
    growth = next((_capacity(fd) for fd in result.findings if fd.id == 'COST-004'), '')
    nodes = _nodes(result, facts)
    return ("<div class='dash%s'>%s%s%s</div><div class='dash%s'>%s%s</div>" %
            (' triple' if growth else '', _distribution(result), _first(result), growth,
             ' pair' if nodes else ' single', nodes, _areas(result)))


def options(result):
    opts = ["<select id='group' aria-label='%s'><option value='all'>%s</option>" % (label('dashboard.area'), label('dashboard.any'))]
    for area in result.area_summary():
        if any(fd.category in area['category_ids'] for fd in result.findings):
            opts.append("<option value='%s'>%s</option>" % (e(area['area_id']), e(area['area'])))
    return ''.join(opts) + '</select>'


CSS = """
:root{--paper:#f3f6fa;--ink:#142d46;--line:#dce4ec;--muted:#52687d;--info:#126087;--blue:#447bb9;
 --crit:#b52b49;--warn:#925004;--bar-track:#e8eef4;--bar-ok:#14857e;--teal:#006f69}
body{font-family:"Pretendard","Apple SD Gothic Neo","Noto Sans KR","Malgun Gothic",Arial,sans-serif}
.wrap{max-width:1248px;padding-top:20px}
header{background:#102b46;border-radius:16px;color:white;padding:19px 25px 0;margin:0 0 14px;border:none}
.mast,.mast nav,.identity,.phead,.forecast,.contrib,.scopeLine{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.mast nav{gap:18px}.mast a,.mast h1{color:#d2e1f0;text-decoration:none;font-size:13px;margin:0}
.mast h1{display:flex;align-items:center;gap:9px;color:white;letter-spacing:.015em}
.mast h1:before{content:"";width:5px;height:13px;border-radius:2px;background:#51d5c6;box-shadow:7px -4px #51d5c6,14px 2px #51d5c6;margin-right:14px}
.mast a:hover,.more:hover{text-decoration:underline}
.identity{justify-content:start;margin-top:15px}.cluster{font-size:25px;line-height:1.3}
.identity .grade{margin-left:auto;font-size:14px;font-weight:600;background:#254660;padding:4px 12px;border-radius:6px}
header .sub{font-size:12px;color:#ccdaea;margin:5px 0 12px}
.facts{border:none;border-top:1px solid #375168;background:none;display:grid;grid-template-columns:repeat(9,1fr);margin:0;gap:10px}
.facts div{background:none;min-width:0;padding:12px 0}.facts span{color:#bfcfe0}.facts strong{font-size:16px}
.facts div:first-child strong{text-transform:uppercase}.facts .green{color:#77e6c7}.facts .yellow{color:#ffcc68}.facts .red{color:#ff98a9}
.dash{display:grid;gap:14px;grid-template-columns:1fr 2fr;margin:14px 0}
.dash.triple{grid-template-columns:1fr 1.2fr 1.22fr}.dash.pair{grid-template-columns:1.3fr 1fr}.dash.single{display:block}
.panel{min-width:0;border:1px solid var(--line);border-radius:14px;background:white;padding:17px 19px;overflow-wrap:anywhere}
.phead{min-height:29px;margin-bottom:10px}.phead h2,.scope h2{margin:0;padding:0;border:none;font-size:16px}
.panel p,.panel small,.forecast span{font-size:12px;color:var(--muted);line-height:1.55}
.panel p{margin:7px 0 2px}.more{color:var(--teal);font-size:12px;font-weight:600;text-decoration:none}
.breakdown{display:grid;grid-template-columns:1fr 1fr;align-items:center;gap:16px;margin:19px 0}
.ring{display:flex;flex-direction:column;justify-content:center;align-items:center;position:relative;aspect-ratio:1;max-width:145px;width:100%;font-size:12px;color:var(--muted)}
.ring svg{position:absolute;width:100%;height:100%;inset:0;transform:rotate(-90deg)}
.ring strong{font-size:30px;line-height:1.12;color:var(--ink)}
.dot,.ring circle,.meter i{background:var(--paint);stroke:var(--paint)}
.ring circle:first-child{stroke:#ecf1f6}
.c{--paint:#d23d59}.w{--paint:#e99929}.i{--paint:#497bc0}.o{--paint:#119885}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px}
.key>*{display:flex;align-items:center;border-bottom:1px solid #edf1f6;padding:5px;color:inherit;font-size:13px;text-decoration:none}
.key b{margin-left:auto;font-size:15px}
.issue{display:flex;align-items:center;gap:6px;border-top:1px solid #e7edf2;padding:10px 3px;line-height:1.45;font-weight:550;font-size:13px}
.issue b{margin-left:auto;font-size:19px;color:var(--muted)}.tag{border-radius:5px;white-space:nowrap}
.panel a:not(.more){text-decoration:none;color:inherit}.panel a:not(.more):hover{background:#f0f6fb;color:var(--info)}
.est{font-size:12px;background:#fff2d9;color:#824500;padding:2px 9px;border-radius:6px}
.forecast{justify-content:start;gap:9px}.forecast strong{font-size:23px;letter-spacing:-.04em}.contrib{font-size:13px;gap:3px}
.meter{flex:1;display:flex;position:relative;background:var(--bar-track);height:9px;border-radius:3px}
.panel>.meter{margin:4px 0 6px}.meter i{display:block;border-radius:inherit;--paint:#13877f}
.meter i.c{--paint:#d23d59}.meter i.w{--paint:#e99929}tr:target td{background:#d9f4ef} .meter em{position:absolute;width:2px;background:#213e59;top:-3px;bottom:-3px}
.switch{display:flex;background:#edf2f6;border-radius:7px;padding:3px;gap:2px}
.switch button{font:inherit;font-size:12px;color:#475d73;border:0;background:transparent;cursor:pointer;padding:4px 10px}
.switch button[aria-pressed=true]{color:white;background:#1e526e;border-radius:5px}
.area,.measure{display:grid;gap:10px;align-items:center;font-size:13px;padding:3px 0;grid-template-columns:minmax(95px,34%) 1fr 26px}
.measure{grid-template-columns:minmax(90px,29%) minmax(40px,12%) 1fr 52px;padding:4px 0}
.measure>span:first-child{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.measure .meter i{--paint:#437aba}.area b,.measure b{text-align:right}.note{display:block;margin-top:7px}
.scope{margin:12px 0 14px;padding:12px 16px;border-radius:8px}.scopeLine{font-size:13px;justify-content:start}
.scopeLine a{margin:0 4px}.scope details{margin-top:5px}.scope .sub{font-size:12px}
h2{font-size:19px;margin-top:30px}h2 small{font-size:13px}.f,.scroll,.prio{border-radius:10px}
.scroll{background:white}.scroll table{margin:0}th{background:#e6eef6}th,td{padding:9px}
.prio{background:white;border:1px solid var(--line);padding:8px 18px 8px 40px!important}
.prio li{padding:10px 0;border-bottom:1px solid #edf0f4;margin:0!important;overflow-wrap:anywhere}
.prio li::marker{color:var(--muted)}.prio a{font-weight:650}.prio li:last-child{border:none}
.nav{padding:12px 0;gap:6px}.nav button{border-radius:6px}.f .src{border-top:1px solid var(--line);padding-top:10px;margin-bottom:0}
.f .src a{display:inline-block;margin:3px 0}.f h3{font-size:16px}.f dd{margin-bottom:9px}
.f details summary{font-weight:600;color:var(--info);background:#eef5fb;padding:8px 12px;border-radius:6px}
.back{position:fixed;right:16px;bottom:14px;background:#143a54;color:white;text-decoration:none;font-size:13px;padding:8px 14px;border-radius:24px;z-index:6}
[hidden]{display:none!important}
@media(max-width:1050px){
 .dash.triple{grid-template-columns:1fr 1.3fr}.triple section:last-child{grid-column:1/-1}
 .facts{grid-template-columns:repeat(5,1fr);gap:4px}.facts div{padding:5px 0}
 .dash.pair{grid-template-columns:1fr 1fr}.panel{padding:14px}.nav{position:static}
}
@media(max-width:760px){
 .wrap{padding:10px 10px 54px}.dash,.dash.triple,.dash.pair{grid-template-columns:1fr;gap:10px;margin:10px 0}
 header{padding:14px}.facts{grid-template-columns:repeat(3,1fr)}.facts strong{font-size:14px}
 .identity .grade{margin-left:0}.cluster{font-size:20px}.mast nav{gap:12px}
 .breakdown{margin:6px 0;grid-template-columns:minmax(96px,130px) 1fr}
 .scopeLine,.phead{gap:5px}.scopeLine h2{width:100%}.measure{gap:5px}.meter{height:8px}
 .prio{padding-left:30px!important}.key>*{padding:6px}.switch button{padding:6px 8px}.panel .more{font-size:13px}
 .f h3 .rid{margin-left:0}.nav button,.nav input,.nav select{min-height:36px}
}
@media print{
 @page{margin:12mm}
 body{print-color-adjust:exact;-webkit-print-color-adjust:exact}
 .dash.triple{grid-template-columns:1fr 1.3fr}.dash.pair{grid-template-columns:1.2fr 1fr}
 .mast nav,.back,.switch button[aria-pressed=false],.more{display:none}
 .panel,.scope,li,tr{break-inside:avoid}h2{break-after:avoid}.scroll{overflow:visible}
 .scroll table,.scroll .matrix{min-width:0;font-size:10px;table-layout:fixed}
 td,th{padding:4px;overflow-wrap:anywhere!important}.bar,.bar .track{min-width:0}.bar .v{width:auto}
}
"""
