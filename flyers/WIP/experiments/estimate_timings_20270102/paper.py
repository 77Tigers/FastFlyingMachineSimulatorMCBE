"""Searches on paper only: graphs that the estimate expects to get light flyers. It asks a hundred times a second, a build takes half a minute.
    python paper.py EXE OUT MOVES/CYCLE SECONDS THREADS SEED HOW [START.t ..]
Each thread goes from graph to changed graph, also to heavier ones with a chance that gets smaller (annealing, HOW = heat:cool:rounds, e.g. 0.5:0.05:3), from a start or a random design of any size. OUT.jsonl gets the lightest graphs of every round."""
import json, math, os, random, sys, threading, time
sys.path.append('../../../../tools'); import graphs


UP = bool(os.environ.get("UP"))  # flyers that go up, with pairs


def main():
    exe, out, speed, seconds, threads, seed, how = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], float(sys.argv[4]), int(sys.argv[5]), sys.argv[6], sys.argv[7]
    (m, c), (hot, cold, rounds), starts = map(int, speed.split('/')), map(float, how.split(':')), [graphs.parse(open(f).read()) for f in sys.argv[8:]]
    space, lock, begun = graphs.Space(exe, m, c, UP, ()), threading.Lock(), time.time()

    def work(number):
        rng = random.Random(f'{seed} {number}')

        def ask(inner):
            graph = space.graph(inner)
            said = graphs.estimate(exe, graph, UP) if graphs.whole(graph) else None
            return (said['expected'], inner, said['loads']) if said and 'text' in said['timing'] else None
        for k in range(int(rounds)):
            now, best, asked, known = None, {}, 0, {}
            begin, end = begun + seconds * k / rounds, begun + seconds * (k + 1) / rounds
            if starts:
                now = ask(space.inner(rng.choice(starts)))
            else:  # the best of some designs
                size = max(4, round(12 * math.exp(rng.gauss(0, 0.5))))
                while time.time() < begin + (end - begin) / 10 or not now:
                    made = space.design(size, rng)
                    one = made and ask(made[0])
                    asked += 1
                    if one and (not now or one[0] < now[0]):
                        now = one
            while (t := time.time()) < end:
                heat = hot * (cold / hot) ** ((t - begin) / (end - begin))
                new = space.child(now[1], rng, [round(x) for x in now[2]])
                if not new:
                    continue
                key = graphs.text(space.graph(new))
                name = hash(key)  # whole graphs would fill the memory
                if name not in known:
                    one, asked = ask(new), asked + 1
                    known[name] = one and (one[0], one[2])
                one = known[name] and (known[name][0], new, known[name][1])
                if one and rng.random() < math.exp(min(0, (now[0] - one[0]) / heat)):
                    now = one
                    best[key] = one
                    if len(best) > 400:
                        best = dict(sorted(best.items(), key=lambda b: b[1][0])[:30])
            top = sorted(best.items(), key=lambda b: b[1][0])[:15]
            with lock, open(out + '.jsonl', 'a') as f:
                for key, (e, _, loads) in top:
                    f.write(json.dumps(dict(expected=e, size=len(loads), text=key, how=how, thread=number, round=k)) + '\n')
                print(f'{how} {number}.{k}: {top[0][1][0]:.2f} with {len(top[0][1][2])} segments, {asked} asked, loads', *sorted(top[0][1][2], reverse=True), flush=True)
    team = [threading.Thread(target=work, args=(n,)) for n in range(threads)]
    for t in team:
        t.start()
    for t in team:
        t.join()


if __name__ == '__main__':
    main()
