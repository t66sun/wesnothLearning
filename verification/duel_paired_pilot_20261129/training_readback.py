"""Measure the actual action margins before and after the batch that generated each label."""
import json
from pathlib import Path
import sys

import torch

from learning.common import read_json, write_json
from learning.data import read_shards
from learning.export import load_model
from learning.model import batch


@torch.inference_mode()
def readback(run):
    receipt = {}
    for arm in ('stock', 'paired'):
        root = run / arm / 'duel'
        history = [h for h in read_json(root / 'state.json')['history'] if h['method'] == 'ppo']
        jobs = [json.loads(line) for line in (root / 'jobs.jsonl').read_text().splitlines()]
        labels = {j['id']: j['paired_rank'] for j in jobs if 'paired_rank' in j}
        margins = []
        for entry in history:
            schedule = read_json(root / 'schedules' / f"ppo-batch-{entry['batch']:06}.json")
            for j in schedule:
                label = labels.get(j['id'])
                if not label or label['original_points'] == label['alternate_points']:
                    continue
                rows = read_shards([j['shard']], partition='train', format_name='duel')
                row, = [r for r in rows if r.get('paired_rank') == label]
                before = Path(j['bots'][label['side'] - 1]).parent / 'model.pt'
                after = root / 'policies' / f"v{int(row['version'][1:]) + 1:06}-sample" / 'model.pt'
                if not after.is_file():
                    assert entry == history[-1]
                    after = root / 'last_ppo.pt'
                values = []
                sign = 1 if label['alternate_points'] > label['original_points'] else -1
                for path in (before, after):
                    model, _ = load_model(path, 'duel')
                    logits, _ = model.eval()(*batch([row], 'cpu'))
                    values.append(sign * float(logits[0,label['other']] - logits[0,label['chosen']]))
                margins.append(dict(game=j['id'], before=values[0], after=values[1], delta=values[1]-values[0]))
        receipt[arm] = dict(validation_games=sum(j['meta']['phase']=='validation' for j in jobs),
                            decisions=sum(h['eligible_decisions'] for h in history),
                            committed_visits=sum(h['committed_decisions'] for h in history),
                            positive_margin_changes=sum(m['delta'] > 0 for m in margins), margins=margins)
    write_json(run / 'training-readback.json', receipt)
    print(json.dumps(receipt))


if __name__ == '__main__':
    torch.set_num_threads(1)
    readback(Path(sys.argv[1]).resolve())
