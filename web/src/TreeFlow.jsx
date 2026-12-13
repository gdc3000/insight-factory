import { ReactFlow, ViewportPortal } from '@xyflow/react';
import '@xyflow/react/dist/base.css';

// The tree canvas pans and zooms in React Flow's viewport. The fixture's tree keeps the mockup's hand-placed
// layout, so the links, pills, and nodes render in the viewport at their canvas positions. The agent's trees
// need an automatic layout as React Flow nodes and edges (milestone 6).
export default function TreeFlow({ children }) {
  return (
    <ReactFlow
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
        <div className="tree-layer" style={{ position: 'absolute', left: 0, top: 0, width: 880, height: 744 }}>
          {children}
        </div>
      </ViewportPortal>
    </ReactFlow>
  );
}
