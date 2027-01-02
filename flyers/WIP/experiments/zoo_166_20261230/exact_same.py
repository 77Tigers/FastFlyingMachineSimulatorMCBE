"""Is there a layout at this PL with exactly the graph that was asked for? exact_layout.py may let another segment that moves alike bring a piston, which is another graph.
usage: python exact_same.py PL SEEDS NEAR FLYER.. (each start has to have the graph itself)"""
import sys,os,re,subprocess,networkx as nx
X=os.path.abspath('target/release/graph-construct.exe'); pl,seeds,near=sys.argv[1],int(sys.argv[2]),sys.argv[3]; O='flyers/WIP/experiments/zoo_166_20261230/out/exact/'; os.makedirs(O,exist_ok=True)
def timing(f): return subprocess.run([X,'timing',f],stdin=subprocess.DEVNULL,capture_output=True,text=True).stdout
def graph(t):
    G=nx.MultiDiGraph(); G.add_nodes_from(range(t.count('word ')))
    for v,k,s,m in re.findall(r'arrow (\d+) (\w+) (\d+) (\d+)',t): G.add_edge(int(s),int(v),k=(k,m))
    return G
same=lambda a,b: nx.is_isomorphic(a,b,edge_match=lambda x,y: sorted(e['k'] for e in x.values())==sorted(e['k'] for e in y.values()))
if __name__=='__main__':
    for f in sys.argv[4:]:
        want=graph(timing(f)); said=[]
        for s in range(seeds):
            out=f'{O}{os.path.basename(f)[:-6]}_{pl}_{s}.flyer'
            text=subprocess.run([sys.executable,'tools/exact_layout.py',os.path.abspath(f),'--pl',pl,'--near',near,'--hard','--same','--time',os.environ.get('SECONDS_EACH','60'),'--jobs','3','--seed',str(s),'--exe',X,'--out',out],stdin=subprocess.DEVNULL,capture_output=True,text=True).stdout
            said.append(('same' if same(want,graph(timing(out))) else 'other') if 'DONE' in text and os.path.exists(out) else ('none' if 'INFEASIBLE' in text else 'no answer'))
            if said[-1]=='same': print('FOUND',out)
        print(os.path.basename(f),said,flush=True)
