import { useRef } from 'react';
import { ReactFlow, ViewportPortal } from '@xyflow/react';
import '@xyflow/react/dist/base.css';

// The tree canvas pans and zooms in React Flow's viewport. The page's build lays the tree out (web/layout.js), and
// the links, pills, and nodes render in the viewport at their canvas positions, w by h. A canvas wider than the space
// it gets opens zoomed out to fit its width, down to MIN_FIT. Zooming keeps canvas y KEEP_Y, where the links into the
// goal bend, at the same height on screen, so the search and biggest-gap column above it still covers only the goal's row.
const MIN_FIT = 0.6, KEEP_Y = 120;
export default function TreeFlow({ w, h, children }) {
  const box = useRef(null);
  const fit = (rf) => {
    const cw = box.current ? box.current.clientWidth : w;
    if (cw >= w) return;
    const zoom = Math.max(MIN_FIT, cw / w);
    rf.setViewport({ x: 0, y: KEEP_Y * (1 - zoom), zoom });
  };
  return (
    <ReactFlow
      ref={box}
      onInit={fit}
      nodes={[]}
      edges={[]}
      defaultViewport={{ x: 0, y: 0, zoom: 1 }}
      minZoom={0.4}
      maxZoom={2}
      panOnScroll
      zoomOnScroll={false}
      zoomOnDoubleClick={false}
      style={{ position: 'absolute', inset: 0, background: 'transparent' }}
    >
      <ViewportPortal>
        <div className="tree-layer" style={{ position: 'absolute', left: 0, top: 0, width: w, height: h }}>
          {children}
        </div>
      </ViewportPortal>
    </ReactFlow>
  );
}
