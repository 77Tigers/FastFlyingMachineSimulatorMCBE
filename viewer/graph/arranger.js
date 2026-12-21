// Arranges a graph off the main thread.
import {layout} from './view.js?v=__GRAPH_HASH__';

onmessage=({data:{job,nodes,edges,how,wide}})=>postMessage({job,points:layout(nodes,edges,how,wide)});
