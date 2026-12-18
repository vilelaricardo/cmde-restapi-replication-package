"""Figures for Section 5.5. Does not edit manuscript or source data.

Usage: python low_budget_figures.py --data data --output output/low-budget-figures
All differences are low minus main, paired by technique and block (0-9).
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

TECHS = ['MIO', 'RANDOM', 'SMARTS', 'WTS']
CRITERIA = ['RPVC', 'SCCC', 'SCC', 'RBPC']
INK, MUTED, FILL, GRID = '#222222', '#686868', '#e4e4e4', '#dedede'
TEXT = {
    'pt': {'coverage': 'Cobertura (%)',
           'change': 'Diferença de cobertura (p.p.; orçamento baixo − principal)',
           'pair': 'Um par de execuções', 'median': 'Mediana das diferenças'},
    'en': {'coverage': 'Coverage (%)',
           'change': 'Coverage difference (percentage points; low budget − main)',
           'pair': 'One execution pair', 'median': 'Median paired difference'},
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))


def save(fig, directory, stem):
    for extension in ('pdf', 'svg', 'png'):
        fig.savefig(directory / (stem + '.' + extension), dpi=220,
                    metadata={'Creator': 'Matplotlib; section 5.5'}
                    if extension == 'pdf' else None)
    plt.close(fig)


def style(ax):
    ax.set_axisbelow(True)
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    ax.tick_params(width=0.6, length=3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    directory = args.output
    directory.mkdir(parents=True, exist_ok=True)
    inputs = {key: args.data / filename for key, filename in
              [('main', 'runs_main.csv'), ('low', 'runs_low_budget.csv')]}
    before = {key: digest(path) for key, path in inputs.items()}
    main_rows, low_rows = read_csv(inputs['main']), read_csv(inputs['low'])
    assert len(main_rows) == 120 and len(low_rows) == 40
    assert len({(r['algorithm'], int(r['block'])) for r in main_rows}) == 120
    assert len({(r['algorithm'], int(r['block'])) for r in low_rows}) == 40
    assert all(r['status'] == 'done' for r in main_rows + low_rows)
    main_index = {(r['algorithm'], int(r['block'])): r for r in main_rows
                  if int(r['block']) < 10}
    low_index = {(r['algorithm'], int(r['block'])): r for r in low_rows}
    assert set(main_index) == set(low_index) == {
        (tech, block) for tech in TECHS for block in range(10)}
    assert all(main_index[key]['pos'] == low_index[key]['pos'] for key in low_index)
    assert all(float(r['PC']) == float(r['OC']) == 100 for r in low_rows)
    assert min(float(r['requests_api']) for r in low_rows) == 601
    assert max(float(r['requests_api']) for r in low_rows) == 610
    low, differences, summaries, points = {}, {}, {}, []
    for criterion in ['RPC'] + CRITERIA:
        low[criterion], differences[criterion], summaries[criterion] = {}, {}, {}
        for tech in TECHS:
            values = np.array([float(low_index[tech, b][criterion]) for b in range(10)])
            reference = np.array([float(main_index[tech, b][criterion]) for b in range(10)])
            delta = values - reference
            low[criterion][tech], differences[criterion][tech] = values, delta
            summaries[criterion][tech] = {
                'n': 10, 'low_median': float(np.median(values)),
                'low_q1': float(np.percentile(values, 25)),
                'low_q3': float(np.percentile(values, 75)),
                'main_matched_median': float(np.median(reference)),
                'median_paired_difference': float(np.median(delta)),
                'negative': int(sum(delta < -1e-10)),
                'zero': int(sum(abs(delta) <= 1e-10)),
                'positive': int(sum(delta > 1e-10)),
            }
            for block in range(10):
                points.append({'criterion': criterion, 'algorithm': tech, 'block': block,
                               'main': reference[block], 'low': values[block],
                               'difference_pp': delta[block]})
    # Verify plotted paired medians against the already reported table, to 1 dp.
    expected = {
        'RPC': [-0.2, 0.0, -0.2, 0.0],
        'RPVC': [-16.3, 7.6, -3.8, 3.8],
        'SCCC': [-9.2, -2.6, -3.9, -1.3],
        'SCC': [-17.8, -3.3, -13.3, -3.3],
        'RBPC': [-18.3, -0.9, -14.5, -0.6],
    }
    for criterion, expected_row in expected.items():
        actual = [summaries[criterion][tech]['median_paired_difference'] for tech in TECHS]
        assert np.allclose(np.round(actual, 1), expected_row), (criterion, actual)

    plt.rcParams.update({
        'font.family': 'DejaVu Serif', 'font.size': 8,
        'axes.labelsize': 8, 'axes.titlesize': 9,
        'xtick.labelsize': 7.2, 'ytick.labelsize': 7.2,
        'axes.edgecolor': MUTED, 'axes.labelcolor': INK,
        'axes.linewidth': 0.6, 'text.color': INK,
        'xtick.color': INK, 'ytick.color': MUTED,
        'pdf.fonttype': 42, 'ps.fonttype': 42,
    })
    rng = np.random.default_rng(20261216)
    offsets = {tech: rng.uniform(-0.15, 0.15, 10) for tech in TECHS}
    limits = {'RPVC': (50, 82), 'SCCC': (80, 94),
              'SCC': (47, 66), 'RBPC': (19, 48)}
    ticks = {'RPVC': [50, 60, 70, 80], 'SCCC': [80, 85, 90],
             'SCC': [50, 55, 60, 65], 'RBPC': [20, 30, 40]}

    for language, labels in TEXT.items():
        fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.55), layout='constrained')
        for ax, criterion in zip(axes, CRITERIA):
            data = [low[criterion][tech] for tech in TECHS]
            ax.boxplot(data, widths=0.55, whis=1.5, patch_artist=True,
                       showfliers=False,
                       boxprops={'facecolor': FILL, 'edgecolor': MUTED, 'linewidth': 0.75},
                       medianprops={'color': INK, 'linewidth': 1.5},
                       whiskerprops={'color': MUTED, 'linewidth': 0.75},
                       capprops={'color': MUTED, 'linewidth': 0.75})
            for i, tech in enumerate(TECHS, 1):
                ax.scatter(i + offsets[tech], low[criterion][tech], s=11,
                           color=INK, alpha=0.6, linewidth=0, zorder=3)
            ax.set_xticks(range(1, 5), TECHS, rotation=45, ha='right')
            ax.set_ylim(*limits[criterion])
            ax.set_yticks(ticks[criterion])
            ax.set_title(criterion)
            ax.yaxis.grid(True, color=GRID, linewidth=0.5)
            style(ax)
        axes[0].set_ylabel(labels['coverage'])
        save(fig, directory, 'fig-low-budget-coverage-' + language)

        fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.55), sharey=True)
        fig.subplots_adjust(left=0.102, right=0.99, top=0.88,
                            bottom=0.28, wspace=0.12)
        for ax, criterion in zip(axes, CRITERIA):
            ax.axvline(0, color='#777777', linestyle=(0, (3, 3)), linewidth=0.8)
            for i, tech in enumerate(TECHS):
                delta = differences[criterion][tech]
                ax.scatter(delta, i + offsets[tech], s=12,
                           color=MUTED, alpha=0.6, linewidth=0, zorder=3)
                median = float(np.median(delta))
                ax.vlines(median, i - 0.24, i + 0.24,
                          color=INK, linewidth=1.5, zorder=5)
            ax.set_xlim(-32, 23)
            ax.set_xticks([-30, -20, -10, 0, 10, 20])
            ax.set_ylim(3.5, -0.5)
            ax.set_yticks(range(4), TECHS)
            ax.set_title(criterion)
            ax.xaxis.grid(True, color=GRID, linewidth=0.5)
            style(ax)
            ax.tick_params(axis='y', length=0)
        fig.supxlabel(labels['change'], y=0.118, fontsize=8)
        handles = [
            Line2D([], [], linestyle='None', marker='o', color=MUTED,
                   markersize=3.5, alpha=0.65, label=labels['pair']),
            Line2D([], [], linestyle='None', marker='|', color=INK,
                   markersize=9, markeredgewidth=1.6, label=labels['median']),
        ]
        fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(0.54, -0.01),
                   ncol=2, frameon=False, fontsize=7, handlelength=1.2,
                   handletextpad=0.4, columnspacing=1.6)
        save(fig, directory, 'fig-budget-differences-' + language)

    with (directory / 'plotted-data.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(points[0]))
        writer.writeheader()
        writer.writerows(points)
    assert before == {key: digest(path) for key, path in inputs.items()}
    manifest = {
        'status': 'descriptive_figures_for_section_5_5',
        'inputs': {key: {'path': str(path), 'sha256': before[key]}
                   for key, path in inputs.items()},
        'pairing': 'algorithm + block, blocks 0-9; 10 pairs per technique',
        'formula': 'coverage_low - coverage_main, in percentage points',
        'summary': 'median of pairwise differences, not difference of campaign medians',
        'display': {'coverage': '10 observations/technique + boxplot, 1.5 IQR whiskers',
                    'paired': '10 differences/technique + median; common -32 to 23 pp scale',
                    'jitter': 'categorical coordinate only; numerical values unchanged',
                    'layout': '7.2 x 2.55 inches, intended for two-column width',
                    'statistics': 'descriptive plots; no new inference or significance markers'},
        'checks': {'input_rows_main': 120, 'input_rows_low': 40, 'matched_pairs': 40,
                   'table_median_differences_match_1dp': True, 'source_csv_unchanged': True},
        'summaries': summaries,
        'outputs': {p.name: digest(p) for p in directory.iterdir()
                    if p.suffix in ('.pdf', '.png', '.svg', '.csv')},
    }
    (directory / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps({'output': str(directory), 'pdfs': 4, 'pngs': 4,
                      'matched_pairs': 40, 'verification': 'passed'}, indent=2))


if __name__ == '__main__':
    main()
