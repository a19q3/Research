"""Typeset the five bilingual structural diagrams. Run from the paper directory."""
from html import escape
from pathlib import Path
from subprocess import run
import math

INK, GRAY, TEAL, VIOLET, AMBER = '#162f40', '#455e76', '#006e68', '#63409d', '#a34413'
TINT = {GRAY:'#eff3f7', TEAL:'#e5f5f2', VIOLET:'#f3effb', AMBER:'#fff2e6', INK:'#eef4f8'}
SUB = '₀₁₂₃₄₅'


class Drawing:
    def __init__(self, zh):
        self.zh = zh

    def tr(self, en, zh):
        return zh if self.zh else en

    def start(self, name, height, title, desc):
        self.file = Path('zh/figures' if self.zh else 'figures') / (name + '.svg')
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" '
            f'viewBox="0 0 1200 {height}" role="img" aria-labelledby="title desc" xml:lang="{self.tr("en","zh-CN")}">',
            f'<title id="title">{escape(title)}</title>', f'<desc id="desc">{escape(desc)}</desc>',
            '<style>text{font-family:"DejaVu Sans","Noto Sans CJK SC","PingFang SC","Microsoft YaHei",sans-serif}</style>',
            f'<rect width="1200" height="{height}" fill="white"/>'
        ]

    def save(self):
        self.file.write_text('\n'.join(self.parts + ['</svg>', '']), encoding='utf-8')
        run(['rsvg-convert', '-f', 'pdf1.5', '-o', self.file.with_suffix('.pdf'), self.file], check=True)

    def text(self, x, y, label, size=30, color=INK, bold=False, anchor='middle'):
        self.parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
                          f'font-weight="{700 if bold else 400}" fill="{color}">{escape(label)}</text>')

    def link(self, x, y, u, v, color=GRAY, arrow=False, dash=False, width=4):
        dotted = ' stroke-dasharray="11 9"' if dash else ''
        self.parts.append(f'<path d="M{x} {y} L{u} {v}" stroke="{color}" stroke-width="{width}"{dotted}/>')
        if arrow:
            a = math.degrees(math.atan2(v-y, u-x))
            self.parts.append(f'<path d="M0 0 L-17 -9 V9 Z" transform="translate({u} {v}) rotate({a})" fill="{color}"/>')

    def split(self, x, y, v):
        self.link(x, y, x, v, '#c3d0d7', width=2)

    def box(self, x, y, w, h, label, color=GRAY, size=31, white=False):
        bg = 'white' if white else TINT[color]
        self.parts.append(f'<rect x="{x-w/2}" y="{y-h/2}" width="{w}" height="{h}" rx="10" '
                          f'fill="{bg}" stroke="{color}" stroke-width="3"/>')
        if label:
            self.text(x, y+size*.34, label, size, color, True)

    def node(self, x, y, label, color, r=35):
        self.parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{TINT[color]}" stroke="{color}" stroke-width="3"/>')
        self.text(x, y+10, label, 31, color, True)

    def structure(self):
        t = self.tr
        self.start('representations', 286, t('Three ways to attach a rule', '三种规则绑定方式'),
                   t('An output can carry a predicate. Resources within one output can have separate predicates. A single rule can bind both resources.',
                     '输出可以携带谓词。同一输出中的资源可以各有谓词，一条关系也可以同时约束两项资源。'))
        for x in (400, 800):
            self.split(x, 10, 266)
        for x, title, note in [
            (200, t('Object', '对象级约束'), t('One rule per output', '按输出绑定')),
            (600, t('Resource', '资源级约束'), t('One output, two rules', '同一输出内分别绑定')),
            (1000, t('Relation', '关系约束'), t('One rule, two endpoints', '一条规则关联两个端点'))]:
            self.text(x, 37, title, 34, INK, True)
            self.text(x, 266, note, 28)
        self.box(516, 140, 165, 170, '', TEAL, white=True)
        self.text(458, 151, 'u', 30, TEAL)
        for i, (y, resource) in enumerate([(98, 'x'), (182, 'y')], 1):
            self.link(160, y, 274, y, GRAY)
            self.box(108, y, 119, 62, 'u'+SUB[i])
            self.node(294, y, 'P'+SUB[i], GRAY)
            self.link(552, y, 690, y, TEAL)
            self.box(532, y, 90, 60, resource, TEAL)
            self.node(703, y, 'P'+SUB[i], TEAL)
            self.link(922, y, 1073, 140, VIOLET)
            self.node(903, y, resource, VIOLET)
        self.box(1090, 140, 130, 73, 'e', VIOLET)
        self.save()

    def square(self):
        t = self.tr
        self.start('semantic-preservation', 294, t('A commuting square', '状态转移与编码的交换图'),
                   t('For a legal action the encoded successor is the successor of the encoded state.',
                     '动作获准执行时，先转移再编码与先编码再转移得到相同后继。'))
        for x, a, b in [(222, 's', 'E(s)'), (978, 's′', 'E(s′)')]:
            self.box(x, 47, 285, 72, a, TEAL, 37)
            self.box(x, 246, 285, 72, b, GRAY, 36)
            self.link(x, 85, x, 207, INK, True)
            self.text(x-40, 158, 'E', 34, INK, True)
        for y, title, color in [(47, t('Source action', '源系统执行动作'), TEAL),
                                (246, t('Target action', '目标系统执行动作'), GRAY)]:
            self.link(367, y+7, 832, y+7, color, True)
            self.text(600, y-8, title+'  a', 30, color)
        self.text(600, 156, t('Same successor', '同一后继状态'), 33, INK, True)
        self.save()

    def locality(self):
        t = self.tr
        self.start('decomposition', 325, t('Two independent claims and a shared limit', '两项独立申请与共享额度'),
                   t('Either order can reach 11 with separate limits. A shared unit of credit disables the second claim.',
                     '独立额度下两种顺序都能到达 11。共用一个单位的额度时，第二项申请不能执行。'))
        self.split(600, 9, 311)
        for x, title, bottom in [
            (300, t('Separate limits', '各自拥有额度'), t('Both orders succeed', '两种次序都成功')),
            (900, t('Shared limit', '共享额度'), t('The second claim fails', '第二项申请失败'))]:
            self.text(x, 36, title, 34, INK, True)
            self.text(x, 311, bottom, 29, TEAL if x == 300 else AMBER)
            for dx, a in [(-147, 'a'), (147, 'b')]:
                self.link(x, 86, x+dx*.585, 131.63, TEAL, True)
                self.text(x+dx*.67, 112, a, 30, TEAL, True)
                if x == 300:
                    self.link(x+dx, 164, x+dx*.39, 211.58, TEAL, True)
                    self.text(x+dx*.72, 242, 'a' if a == 'b' else 'b', 30, TEAL, True)
                else:
                    self.link(x+dx, 164, x+dx*.37, 213.14, AMBER, dash=True)
                    u = x+dx*.56
                    self.link(u-10, 188, u+10, 208, AMBER)
                    self.link(u+10, 188, u-10, 208, AMBER)
                self.box(x+dx, 164, 115, 54, '10' if a == 'a' else '01', TEAL)
            self.box(x, 86, 115, 54, '00', GRAY)
            self.box(x, 242, 115, 54, '11', TEAL if x == 300 else AMBER)
        self.save()

    def execution(self):
        t = self.tr
        self.start('execution', 235, t('Five independent updates', '五项独立更新'),
                   t('Replacing one shared output five times makes a chain. Five disjoint spends have no dependency edges.',
                     '共用输出的五次替换形成一条链。分开花费五个输出时没有依赖边。'))
        for y, title, den, c in [(59, t('Packed', '合并存放'), 5, GRAY),
                                 (176, t('Split', '分开存放'), 1, TEAL)]:
            self.text(14, y+11, title, 32, c, True, 'start')
            for j in range(5):
                x = 240+154*j
                self.box(x, y, 95, 68, 'T'+SUB[j+1], c, 32)
                if den == 5 and j < 4:
                    self.link(x+49, y, x+104, y, c, True)
            self.text(942, y+10, f'W = 5,  D = {den}', 30, c, True, 'start')
        self.link(12, 117, 1187, 117, '#c3d0d7', width=2)
        self.save()

    def discovery(self):
        t = self.tr
        self.start('discovery', 312, t('Discovering every rule for one resource', '发现一项资源的全部规则'),
                   t('Three incidence probes and a maintained adjacency list give the same answer. Inserting the third rule also changes the list.',
                     '逐点探测三项关联与读取维护好的邻接表得到同一答案。引入第三条规则时还需更新邻接表。'))
        self.split(600, 10, 248)
        for x, title in [(300,t('Scan incidence bits','逐项探测隐式关联')), (900,t('Maintain an index','维护显式邻接表'))]:
            self.text(x, 39, title, 34, INK, True)
            self.box(x, 105, 135, 62, 'R₁', AMBER)
        for i in range(3):
            x = 300+(i-1)*166
            self.link(300, 135, x, 191, GRAY, dash=True)
            self.box(x, 213, 133, 64, 'C'+SUB[i+1]+' = '+str(int(i!=2)), GRAY, 28)
        self.link(900, 137, 900, 177, TEAL, True)
        for i, label in enumerate((t('size  2','长度  2'), 'C₁', 'C₂')):
            self.box(900+(i-1)*156, 213, 146, 64, label, TEAL, 29)
        self.text(600, 297, t('Complete answer for R₁', 'R₁ 的完整答案')+'    {C₁, C₂}', 31, INK, True)
        self.save()


if __name__ == '__main__':
    for chinese in (False, True):
        fig = Drawing(chinese)
        fig.structure()
        fig.square()
        fig.locality()
        fig.execution()
        fig.discovery()
