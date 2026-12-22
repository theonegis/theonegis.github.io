import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
YEAR_MIN, YEAR_MAX = 2022, 2026
SECTIONS = ('info', 'research', 'students', 'admissions', 'social', 'english')


def render_paper(paper, students):
    english = paper['language'] == 'en'
    name = 'Zhenyu Tan' if english else '谭振宇'
    authors = escape(paper['authors']).replace(name, f'<strong>{name}</strong>')
    if students:
        first, rest = authors.split(', ' if english else '，', 1)
        authors = f'<strong>{first}</strong>' + (', ' if english else '，') + rest

    url = escape(paper['url'])
    title = escape(paper['title'])
    journal = escape(paper['journal'])
    detail = f'{paper["year"]}, {escape(paper["citation"])}'
    credit = ''
    if students and english:
        credit = f'<span class="first-author">第一作者：{escape(paper["student"])}</span>'
    if students and paper.get('undergraduate'):
        credit = '<span class="first-author">本科生第一作者</span>'
    return (
        f'<li class="paper"><div lang="{paper["language"]}">'
        f'<a href="{url}" target="_blank" rel="noopener">{title}</a>'
        f'<p>{authors}</p><p><cite>{journal}</cite>, {detail}</p>'
        f'</div>{credit}</li>'
    )


def render_publications(papers, roster=None):
    students = roster is not None
    groups = {}
    for paper in papers:
        if not YEAR_MIN <= paper['online_year'] <= YEAR_MAX:
            continue
        name = 'Zhenyu Tan' if paper['language'] == 'en' else '谭振宇'
        if name not in paper['authors']:
            raise ValueError(f'Missing author in {paper["title"]}')
        if students:
            if not (paper['corresponding'] and paper.get('student')):
                continue
            label = paper['student']
        else:
            if not (paper['corresponding'] or paper['authors'].startswith(name)):
                continue
            label = '网络首发' if paper.get('in_press') else str(paper['year'])
        groups.setdefault(label, []).append(paper)

    if students:
        lines = ['<h3>学生论文发表</h3>']
        # Follow the roster, then include first authors outside the graduate list.
        labels = [name for name in roster if name in groups]
        labels.extend(name for name in groups if name not in roster)
    else:
        lines = [
            '<h3>论文发表<small class="inline-block text-sm font-normal text-slate-600">'
            '（近五年第一/通讯作者）</small></h3>'
        ]
        labels = sorted(groups, key=lambda key: (key == '网络首发', key), reverse=True)
    for label in labels:
        group = groups[label]
        lines.append(f'<h4 class="paper-group">{escape(label)}</h4>')
        lines.append('<ol class="papers">')
        lines.extend('    ' + render_paper(p, students) for p in group)
        lines.append('</ol>')
    return '\n                    '.join(lines)


def build_homepage():
    content = (ROOT / 'template.html').read_text(encoding='utf-8')
    papers = json.loads((ROOT / 'publications.json').read_text(encoding='utf-8'))
    if len({p['url'] for p in papers}) != len(papers):
        raise ValueError('Duplicate publication URL')

    for section_id in SECTIONS:
        section = (ROOT / 'sections' / f'{section_id}.html').read_text(encoding='utf-8')
        if section_id in ('research', 'students'):
            marker = f'<!-- {section_id}-publications -->'
            if section.count(marker) != 1:
                raise ValueError(f'Expected one {marker}')
            roster = None
            if section_id == 'students':
                student_list = section.split('id="tab-students-list"')[1].split('id="tab-students-pubs"')[0]
                roster = re.findall(r'<(?:dd|p)\b[^>]*>\s*([^<\s]+)', student_list)
            section = section.replace(marker, render_publications(papers, roster))
        pattern = rf'(<div id="section-{section_id}"[^>]*>)\s*</div>'
        content, count = re.subn(pattern, lambda m: m[1] + section + '</div>', content)
        if count != 1:
            raise ValueError(f'Expected one placeholder for {section_id}')

    (ROOT / 'index.html').write_text(content, encoding='utf-8')


if __name__ == '__main__':
    build_homepage()
