"""Coverage and collision rules for the 18 monitored fixtures."""
MODELS = ['table', 'obstacle', 'workstation'] + [f'bin{i}' for i in range(3)]
MODELS += [f'{axis}{i}_{side}' for axis in 'xy' for i in range(3) for side in (-1, 1)]
TOPICS = {f"/world/cell/model/{name}/link/{'frame' if name=='workstation' else 'body'}/sensor/touch/contact"
          for name in MODELS}


def task_coverage(data):
    counts = data.get('by_topic', {})
    # Gazebo publishes on contact. Only these five fixtures have expected
    # contact in every completed trial. Silent walls remain unverified.
    return (set(counts) == TOPICS and all(n >= 0 for n in counts.values())
            and all(counts[t] > 0 for t in TOPICS if t.split('/')[4] in
                    {'table', 'obstacle', 'bin0', 'bin1', 'bin2'})
            and sum(counts.values()) == data.get('frames'))


def unintended(pair):
    # Bin/part contacts and the fixed base mounting are expected.
    a, b = sorted(pair)
    return (any(n.startswith('fr3::') for n in pair)
            and not (a.startswith('fr3::fr3_link0::') and b.startswith('table::')))
