"""Local analysis. Put complete ratings_*.csv files in a private inbox."""
import argparse
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
import json
import tempfile
from validate import records, FORM, panel, read_manifest, analyze
from fit_pilot import run


def collect(base):
    base = Path(base).resolve()
    if Path(__file__).resolve().parent in [base, *base.parents]:
        raise ValueError("请把数据放在项目仓库之外")
    manifest = base / 'shots.csv'
    shots = read_manifest(manifest)
    forms = sorted((base/'inbox').glob('ratings_*.csv'))
    if len(forms) < 2:
        raise ValueError("请将至少两位独立专家导出的 ratings_*.csv 原件放入 inbox 文件夹")
    raters=[]
    for f in forms:
        names = {r['rater_id'] for r in records(f,FORM)}
        if len(names)!=1:
            raise ValueError(f"每个文件只能包含一个评审编号。请检查 {f.name}")
        raters.append(names.pop())
    raters = panel(raters)
    initial = analyze(shots,raters,forms)
    folder = Path(tempfile.mkdtemp(prefix=datetime.now().strftime('results_%Y%m%d_%H%M%S_'),dir=base))
    def save(name, values):
        target = folder/(name+'.json')
        target.write_text(json.dumps(values,allow_nan=False,ensure_ascii=False,indent=2),encoding='utf-8')
    save('agreement',initial)
    def show(n):
        return '未定义' if n is None else f'{n:.3f}'
    cov = initial['coverage']
    metrics = initial['metrics']
    text=['OpenShotScore 独立试评分析', '',
          f'专家 {len(raters)} 位，球员 {initial["players"]} 人，共 {len(shots)} 次罚球。',
          f'全员评分完整 {cov["panel_complete"]} 条，占 {cov["complete_over_all"]:.1%}。',
          '单次评分绝对一致性 ICC(A,1)  '+show(metrics['icc_A_1']),
          '平均评分绝对一致性 ICC(A,k)  '+show(metrics['icc_A_k']),
          '各项缺评次数  '+str(cov['na_by_item']), '']
    if cov['players_with_complete_panel']>=3:
        pred=folder/'predictions'
        run(SimpleNamespace(manifest=manifest,raters=raters,forms=forms,key=base/'key.csv',
                            features=base/'local_features.csv',out=pred))
        for method,title in [('training_mean','其他球员均值'),('ridge','按人留一岭回归')]:
            values=analyze(shots,raters,forms,predictions=pred/(method+'.csv'))
            save(method, values)
            m=values['metrics']
            text.extend([title,f"有效对照 {values['coverage']['matched']} 条",
                         'MAE  '+show(m['mae'])+' 分，RMSE  '+show(m['rmse'])+
                         ' 分，Spearman  '+show(m['spearman']),
                         '按人等权 MAE  '+show(m['player_equal_mae'])+' 分',''])
    else:
        text += ['完整记录来自不足三名球员，本次只计算专家一致性。']
    text += ['试评检验本批骨架评分的可操作性。正式研究应使用独立样本。',
             'JSON 中的区间按球员重抽，未重新拟合模型。球员少时区间仅作探索。']
    (folder/'分析结果.txt').write_text('\n'.join(text),encoding='utf-8-sig')
    return folder


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private',type=Path)
    try:
        print('结果目录',collect(parser.parse_args().private))
    except (ValueError,OSError) as exc:
        parser.exit(2,'未生成完整报告。'+str(exc)+'\n')
