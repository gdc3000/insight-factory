// Generated from the approved v6 mockup markup, then edited by hand.
import { Fragment } from 'react';
import { css, pd } from '../ui.js';
import { COMPANY } from '../model/load.js';

export default function PageDesktop({ v }) {
  return (
    <div style={{"width": "100%", "minHeight": "100vh", "display": "flex", "flexDirection": "column", "background": "#F4F5F7", "fontFamily": "Inter, system-ui, sans-serif", "fontSize": "14px", "color": "#16181D"}} className="dk">{" "}
      <header style={{"height": "56px", "flex": "none", "boxSizing": "border-box", "display": "flex", "alignItems": "center", "gap": "20px", "padding": "0 24px", "background": "#FFFFFF", "borderBottom": "1px solid #E3E5E9"}}>{" "}
        <div style={{"display": "flex", "alignItems": "center", "gap": "10px"}}>{" "}
          <svg aria-hidden="true" width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="#16181D" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <circle cx="11" cy="4.5" r="2.5"></circle>
            <circle cx="4.5" cy="17.5" r="2.5"></circle>
            <circle cx="17.5" cy="17.5" r="2.5"></circle>
            <path d="M11 7v4M11 11H4.5v4M11 11h6.5v4"></path></svg>{" "}
          <span style={{"fontWeight": "700", "fontSize": "15px"}}>{"Insight Factory"}</span>{" "}</div>{" "}
        <span style={{"width": "1px", "height": "20px", "background": "#E3E5E9"}}></span>{" "}
        <span style={{"fontSize": "14px", "fontWeight": "600"}}>{COMPANY.name}</span>{" "}
        <span style={{"display": "inline-flex", "alignItems": "center", "height": "20px", "padding": "0 8px", "borderRadius": "10px", "background": "#EEF0F3", "fontSize": "11px", "fontWeight": "500", "color": "#4A5058"}}>{COMPANY.chip}</span>{" "}
        <nav aria-label="Views" style={{"display": "flex", "alignSelf": "stretch", "gap": "4px", "marginLeft": "16px"}}>{" "}
          <a href="#/" style={{"display": "flex", "alignItems": "center", "padding": "0 12px", "fontSize": "14px", "textDecoration": "none", "fontWeight": "500", "color": "#5B616B", "boxShadow": "none"}}>{"Tree"}</a>{" "}
          <a href="#/metrics" aria-current={v.navM.cur} style={css(`display: flex; align-items: center; padding: 0 12px; font-size: 14px; text-decoration: none; ${v.navM.st}`)}>{"Metrics"}</a>{" "}
          <a href="#/drivers" aria-current={v.navD.cur} style={css(`display: flex; align-items: center; padding: 0 12px; font-size: 14px; text-decoration: none; ${v.navD.st}`)}>{"Drivers"}</a>{" "}
          <a href="#/agenda" style={{"display": "flex", "alignItems": "center", "padding": "0 12px", "fontSize": "14px", "textDecoration": "none", "fontWeight": "500", "color": "#5B616B", "boxShadow": "none"}}>{"Learning agenda"}</a>{" "}</nav>{" "}
        <div style={{"flex": "1"}}></div>{" "}
        <div style={{"position": "relative", "zIndex": "30"}}>{" "}
          <button aria-haspopup="listbox" aria-expanded={v.asOpen} style={{"display": "flex", "alignItems": "center", "gap": "8px", "height": "32px", "padding": "0 10px 0 12px", "boxSizing": "border-box", "border": "1px solid #D5D8DE", "borderRadius": "8px", "background": "#FFFFFF", "fontFamily": "inherit", "fontSize": "13px", "color": "#16181D", "cursor": "pointer"}} onClick={v.toggleAsOf}>
            <span style={{"color": "#5B616B"}}>{"As of"}</span>
            <span style={{"fontWeight": "600"}}>{v.asLabel}</span>
            <svg aria-hidden="true" width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="#5B616B" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
              <path d="M3 4.5l3 3 3-3"></path></svg></button>{" "}{v.asOpen ? (<>{" "}
            <div role="listbox" aria-label="As of" style={{"position": "absolute", "right": "0", "top": "40px", "width": "420px", "boxSizing": "border-box", "padding": "6px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "10px", "boxShadow": "0 12px 32px rgba(22,24,29,.16)", "display": "flex", "flexDirection": "column", "gap": "2px"}}>{" "}{(v.asOfGroups || []).map((g, gI) => (<Fragment key={gI}>{" "}
                <div style={{"padding": "8px 10px 4px", "fontSize": "11px", "lineHeight": "14px", "fontWeight": "600", "letterSpacing": "0.06em", "textTransform": "uppercase", "color": "#5B616B"}}>{g.label}</div>{" "}{(g.items || []).map((o, oI) => (<Fragment key={oI}>{" "}
                  <button role="option" aria-selected={o.on} style={css(`display: flex; align-items: baseline; gap: 10px; width: 100%; padding: 7px 10px; box-sizing: border-box; border: none; border-radius: 6px; background: ${o.bg}; text-align: left; font-family: inherit; cursor: pointer; color: #16181D`)} onClick={o.pick}>
                    <span style={{"flex": "none", "width": "84px", "fontSize": "12px", "color": "#5B616B"}}>{o.date}</span>
                    <span style={css(`flex: 1; font-size: 13px; line-height: 18px; font-weight: ${o.fw}`)}>{o.title}</span>{o.isReview ? (<>
                      <span style={{"flex": "none", "height": "20px", "padding": "0 7px", "display": "inline-flex", "alignItems": "center", "border": "1px solid #16181D", "borderRadius": "10px", "fontSize": "11px", "fontWeight": "600"}}>{"Leadership review"}</span></>) : null}</button>{" "}</Fragment>))}{" "}</Fragment>))}{" "}</div>{" "}</>) : null}{" "}</div>{" "}</header>{" "}
      <main style={{"flex": "1", "minHeight": "0", "overflowY": "auto", "boxSizing": "border-box", "padding": "20px 32px 40px", "display": "flex", "flexDirection": "column", "gap": "20px"}}>{" "}{v.isNode ? (<>
          <div style={{"display": "flex", "flexDirection": "column", "gap": "20px"}}>{" "}
            <div style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
              <a href="#/metrics" style={{"alignSelf": "flex-start", "fontSize": "13px", "fontWeight": "500"}}>{"← All metrics"}</a>{" "}
              <div style={{"position": "relative", "display": "flex", "alignItems": "center", "flexWrap": "wrap", "gap": "8px 10px"}}>{" "}
                <span className="nb" style={css(`margin: 0; min-width: 26px; height: 26px; font-size: 13px; line-height: 26px; background: ${v.nbBg}; color: ${v.nbFg}`)}>{v.nd.num}</span>{" "}
                <h1 style={{"margin": "0", "fontSize": "24px", "lineHeight": "30px", "fontWeight": "700"}}>{v.nd.name}</h1>{" "}{v.hasMove ? (<>
                  <span style={css(`cursor: help; height: 22px; box-sizing: border-box; padding: 0 9px; display: inline-flex; align-items: center; border-radius: 11px; border: 1px solid ${v.move.bd}; background: ${v.move.bg}; color: ${v.move.fg}; font-size: 12px; font-weight: 600; white-space: nowrap`)} onPointerEnter={v.mvHover} onPointerLeave={v.unhover}>{v.move.word}</span></>) : null}{" "}{v.mvTipOn ? (<>
                  <div role="tooltip" style={{"position": "absolute", "left": "0", "top": "34px", "width": "300px", "zIndex": "6", "boxSizing": "border-box", "padding": "10px 12px", "display": "flex", "flexDirection": "column", "gap": "6px", "background": "#16181D", "color": "#E3E5E9", "borderRadius": "8px", "boxShadow": "0 8px 24px rgba(22,24,29,.22)", "fontSize": "12px", "lineHeight": "17px"}}>
                    <span style={{"fontWeight": "700", "color": "#FFFFFF"}}>{v.move.word}</span>{(v.mvTip || []).map((tl, tlI) => (<Fragment key={tlI}>
                      <span>{tl}</span></Fragment>))}</div></>) : null}{" "}</div>{" "}
              <p style={{"margin": "0", "maxWidth": "720px", "fontSize": "14px", "lineHeight": "21px", "color": "#2B3038"}}>{v.nd.biz}</p>{" "}</div>{" "}
            <div style={{"display": "grid", "gridTemplateColumns": "minmax(0, 1fr) 380px", "gap": "20px", "alignItems": "start"}}>{" "}
              <div style={{"display": "flex", "flexDirection": "column", "gap": "16px"}}>{" "}
                <section aria-label="Value" style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                  <div style={{"display": "flex", "alignItems": "baseline", "flexWrap": "wrap", "gap": "6px 12px"}}>{" "}
                    <span style={{"fontSize": "28px", "lineHeight": "1.1", "fontWeight": "700"}}>{v.nd.value}</span>{" "}{v.nd.hasCtx ? (<>
                      <span style={{"fontSize": "13px", "color": "#4A5058"}}>{v.nd.ctx}</span></>) : null}{" "}{v.nd.hasPace ? (<>
                      <span style={{"display": "inline-flex", "alignItems": "center", "gap": "8px", "fontSize": "13px"}}>
                        <span className="cp" style={css(`color: ${v.nd.pace.fg}; background: ${v.nd.pace.bg}; border-color: ${v.nd.pace.bd}`)}>
                          <span aria-hidden="true" style={{"fontWeight": "700"}}>{v.nd.pace.g}</span>{v.nd.pace.word}</span>
                        <span style={{"fontWeight": "600"}}>{v.nd.pace.short}</span></span></>) : null}{" "}</div>{" "}{v.ch.measured ? (<>{" "}
                    <div style={{"flex": "none", "display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                      <div style={{"display": "flex", "gap": "8px"}}>{" "}
                        <div style={{"position": "relative", "width": "40px", "height": "200px", "flex": "none", "fontSize": "10.5px", "lineHeight": "12px", "color": "#5B616B", "textAlign": "right"}}>{" "}
                          <span style={css(`position: absolute; right: 0; top: ${v.ch.yMaxLab}px`)}>{v.ch.maxLab}</span>{" "}
                          <span style={css(`position: absolute; right: 0; top: ${v.ch.yMinLab}px`)}>{v.ch.minLab}</span>{" "}</div>{" "}
                        <div style={{"flex": "1", "minWidth": "0", "display": "flex", "flexDirection": "column", "gap": "4px"}}>{" "}
                          <div style={{"position": "relative", "height": "200px"}}>{" "}
                            <div style={css(`position: absolute; left: 0; right: 0; top: ${v.ch.yMax}px; height: 1px; background: #E3E5E9`)}></div>{" "}
                            <div style={css(`position: absolute; left: 0; right: 0; top: ${v.ch.yMin}px; height: 1px; background: #E3E5E9`)}></div>{" "}
                            <svg role="img" aria-label={v.ch.alt} viewBox="0 0 1000 200" preserveAspectRatio="none" style={{"position": "absolute", "left": "0", "top": "0", "width": "100%", "height": "200px", "overflow": "visible"}}>
                              <path d={v.ch.area} fill="#3A3F48" fillOpacity="0.08" stroke="none"></path>
                              <path d={v.ch.line} fill="none" stroke="#3A3F48" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" vectorEffect="non-scaling-stroke"></path>
                              <path d={v.ch.pace} fill="none" stroke="#16181D" strokeWidth="1.5" strokeDasharray="5 4" vectorEffect="non-scaling-stroke"></path></svg>{" "}{v.ch.hasPace ? (<>{" "}
                              <div role="img" aria-label={v.ch.tLabel} style={css(`position: absolute; left: ${v.ch.tXp}%; top: ${v.ch.tY}px; width: 8px; height: 8px; margin: -4px 0 0 -4px; background: #16181D; transform: rotate(45deg)`)}></div>{" "}
                              <span style={css(`position: absolute; right: 0; top: ${v.ch.tLabTop}px; padding: 0 3px; border-radius: 3px; background: rgba(255,255,255,.85); font-size: 10.5px; line-height: 14px; font-weight: 600; color: #16181D; white-space: nowrap`)}>{v.ch.tLabel}</span>{" "}</>) : null}{" "}{(v.ch.marks || []).map((mk, mkI) => (<Fragment key={mkI}>{" "}
                              <div role="img" aria-label={mk.label} title={mk.label} style={css(`position: absolute; left: ${mk.xp}%; top: ${mk.y}px; width: 14px; height: 14px; margin: -7px 0 0 -7px; box-sizing: border-box; border-radius: 50%; border: 2px solid #3D4350; background: rgba(255,255,255,.6)`)}></div>{" "}</Fragment>))}{" "}
                            <div style={css(`position: absolute; left: ${v.ch.endXp}%; top: ${v.ch.endY}px; width: 8px; height: 8px; margin: -4px 0 0 -4px; border-radius: 50%; background: #3A3F48; box-shadow: 0 0 0 2px #FFFFFF`)}></div>{" "}</div>{" "}
                          <div style={{"display": "flex", "justifyContent": "space-between", "fontSize": "10.5px", "lineHeight": "12px", "color": "#5B616B"}}>
                            <span>{"Jan 2024"}</span>
                            <span>{"Dec 2025"}</span></div>{" "}</div>{" "}</div>{" "}{v.ch.tooLittle ? (<>
                        <div style={{"paddingLeft": "48px", "fontSize": "12px", "lineHeight": "16px", "color": "#5B616B"}}>{"Too little history to flag."}</div></>) : null}{" "}</div>{" "}</>) : null}{" "}{v.ch.notMeasured ? (<>{" "}
                    <div className="hatch" style={{"display": "flex", "flexDirection": "column", "alignItems": "center", "justifyContent": "center", "gap": "4px", "height": "200px", "border": "1px dashed #B9BEC6", "borderRadius": "8px", "fontSize": "13px", "color": "#2B3038"}}>{" "}
                      <span style={{"fontWeight": "600"}}>{"No data yet"}</span>{" "}{v.hasWait ? (<>
                        <span>{"Waits on "}{v.waitName}{", "}{v.waitDue}</span></>) : null}{" "}</div>{" "}</>) : null}{" "}</section>{" "}{v.nd.hasMoves ? (<>{" "}
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                    <h2 className="lb">{"Fact finding"}</h2>{" "}{(v.nd.moves || []).map((m, mI) => (<Fragment key={mI}>{" "}
                      <div style={{"display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                        <div style={{"display": "flex", "alignItems": "center", "flexWrap": "wrap", "gap": "8px"}}>
                          <span className="cp" style={css(`color: ${m.fg}; background: ${m.bg}; border-color: ${m.bd}`)}>{m.word}</span>
                          <span style={{"fontSize": "13px", "lineHeight": "18px"}}>{m.sentence}</span></div>{" "}{m.hasFinding ? (<>
                          <div style={{"display": "flex", "flexDirection": "column", "gap": "2px", "paddingLeft": "12px", "borderLeft": "2px solid #E3E5E9"}}>
                            <span style={{"fontSize": "13px", "lineHeight": "18px"}}>{m.finding}</span>
                            <span style={{"fontSize": "12px", "lineHeight": "16px", "color": "#5B616B"}}>
                              <span className="mono">{m.rid}</span>{" · "}{m.by}{m.pending ? (<>{" · Proposed"}</>) : null}</span></div></>) : null}{" "}</div>{" "}</Fragment>))}{" "}</section>{" "}</>) : null}{" "}{v.nd.hasFormula ? (<>{" "}
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                    <h2 className="lb">{"Formula"}</h2>{" "}
                    <div className="code" style={{"whiteSpace": "normal"}}>{v.nd.formula}</div>{" "}
                    <div style={{"display": "flex", "flexWrap": "wrap", "gap": "6px"}}>{(v.nd.terms || []).map((tm, tmI) => (<Fragment key={tmI}>
                        <button style={{"height": "28px", "padding": "0 10px", "border": "1px solid #D5D8DE", "borderRadius": "14px", "background": "#FFFFFF", "fontFamily": "inherit", "fontSize": "12px", "color": "#16181D", "cursor": "pointer"}} onClick={tm.go}>{tm.label}</button></Fragment>))}</div>{" "}</section>{" "}</>) : null}{" "}{v.showDrv ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}{v.hasDrivers ? (<>
                      <h2 className="lb">{"What drives it"}</h2></>) : null}{" "}{(v.drivers || []).map((dv, dvI) => (<Fragment key={dvI}>{" "}
                      <div style={{"display": "flex", "flexDirection": "column", "gap": "4px", "paddingTop": "10px", "borderTop": "1px solid #ECEEF1"}}>{" "}
                        <div title={dv.stmt} style={{"display": "flex", "alignItems": "center", "gap": "8px"}}>
                          <button className="mono" style={{"flex": "none", "padding": "0", "border": "none", "background": "none", "fontSize": "12px", "fontWeight": "500", "color": "#1B48B0", "cursor": "pointer", "textDecoration": "underline"}} onClick={dv.go}>{dv.name}</button>
                          <button style={{"flex": "1", "minWidth": "0", "padding": "0", "border": "none", "background": "none", "textAlign": "left", "fontFamily": "inherit", "fontSize": "14px", "lineHeight": "20px", "fontWeight": "600", "color": "#1B48B0", "cursor": "pointer"}} onClick={dv.goFrom}>{dv.from}</button>
                          <span className="cp" style={css(`flex: none; color: ${dv.c.fg}; background: ${dv.c.bg}; border-color: ${dv.c.bd}`)}>{dv.c.hasDots ? (<>
                              <span className="ds">{(dv.c.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                                  <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{dv.c.label}</span></div>{" "}{(dv.research || []).map((x, xI) => (<Fragment key={xI}>{" "}
                          <div style={{"display": "flex", "flexDirection": "column", "gap": "3px", "padding": "6px 0 2px 12px", "borderLeft": "2px solid #ECEEF1"}}>{" "}
                            <div style={{"display": "flex", "flexWrap": "wrap", "alignItems": "flex-start", "gap": "4px 8px"}}>
                              <span className="cp" style={css(`flex: none; color: ${x.c.fg}; background: ${x.c.bg}; border-color: ${x.c.bd}`)}>{x.c.hasDots ? (<>
                                  <span className="ds">{(x.c.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                                      <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{x.c.label}</span>
                              <span style={{"flex": "1 1 220px", "minWidth": "0", "fontSize": "13px", "lineHeight": "19px"}}>{x.finding}{x.pending ? (<>
                                  <span style={{"color": "#4A5058", "fontWeight": "600"}}>{" · Proposed"}</span></>) : null}</span></div>{" "}
                            <details>
                              <summary style={{"cursor": "pointer", "fontSize": "12px", "color": "#4A5058"}}>{"Method"}</summary>
                              <div style={{"marginTop": "4px", "display": "flex", "flexDirection": "column", "gap": "2px", "fontSize": "12px", "lineHeight": "17px", "color": "#2B3038"}}>
                                <span>{x.method}{". "}{x.how}</span>
                                <span>{x.effect}</span>
                                <span>{"Sample: "}{x.sample}</span>{x.hasCaveat ? (<>
                                  <span>{x.caveat}</span></>) : null}
                                <span style={{"color": "#5B616B"}}>
                                  <span className="mono">{x.id}</span>{" · "}{x.by}</span>
                                <a href="#" style={{"display": "inline-flex", "alignItems": "center", "gap": "5px"}} onClick={pd()}>{x.link}
                                  <svg aria-hidden="true" width="9" height="9" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                                    <path d="M4.5 2.5h5v5M9.5 2.5l-7 7"></path></svg></a></div></details>{" "}</div>{" "}</Fragment>))}{" "}{dv.noResearch ? (<>
                          <span style={{"paddingLeft": "14px", "fontSize": "13px", "color": "#5B616B"}}>{"No research yet."}</span></>) : null}{" "}{dv.pend ? (<>
                          <span style={{"paddingLeft": "14px", "fontSize": "13px", "color": "#4A5058"}}>{dv.stmt}</span></>) : null}{" "}</div>{" "}</Fragment>))}{" "}{v.hasFeeds ? (<>{" "}
                      <div style={css(`display: flex; align-items: center; flex-wrap: wrap; gap: 6px; padding-top: ${v.feedsPad}; border-top: ${v.feedsBd}`)}>
                        <span style={{"fontSize": "12px", "fontWeight": "600", "color": "#4A5058"}}>{"Drives"}</span>{(v.feeds || []).map((f, fI) => (<Fragment key={fI}>
                          <button title={f.how} style={{"height": "28px", "padding": "0 10px", "border": "1px solid #D5D8DE", "borderRadius": "14px", "background": "#FFFFFF", "fontFamily": "inherit", "fontSize": "12px", "color": "#16181D", "cursor": "pointer"}} onClick={f.go}>{f.label}</button></Fragment>))}</div>{" "}</>) : null}{" "}</section></>) : null}{" "}</div>{" "}
              <div style={{"display": "flex", "flexDirection": "column", "gap": "16px"}}>{" "}{v.showT ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                    <h2 className="lb">{"Target"}</h2>{" "}{v.nd.t.has ? (<>{" "}
                      <div style={{"display": "grid", "gridTemplateColumns": "96px 1fr", "gap": "8px 12px", "fontSize": "13px", "lineHeight": "18px"}}>{" "}
                        <span style={{"color": "#5B616B"}}>{"Target"}</span>
                        <span style={{"fontWeight": "600"}}>{v.nd.t.target}</span>{" "}
                        <span style={{"color": "#5B616B"}}>{"Counts from"}</span>
                        <span>{v.nd.t.from}</span>{" "}
                        <span style={{"color": "#5B616B"}}>{"Agreed by"}</span>
                        <span>{v.nd.t.agreed}</span>{" "}
                        <span style={{"color": "#5B616B"}}>{"Set in"}</span>
                        <span style={{"display": "flex", "flexDirection": "column", "gap": "2px"}}>{(v.nd.t.docs || []).map((dc, dcI) => (<Fragment key={dcI}>
                            <a href="#" style={{"display": "inline-flex", "alignItems": "center", "gap": "5px"}} onClick={pd()}>{dc.title}
                              <svg aria-hidden="true" width="9" height="9" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                                <path d="M4.5 2.5h5v5M9.5 2.5l-7 7"></path></svg></a></Fragment>))}</span>{" "}</div>{" "}{v.nd.t.hasRests ? (<>
                        <div style={css(`font-size: 13px; line-height: 18px; font-weight: ${v.nd.t.restsFw}; color: ${v.nd.t.restsFg}`)}>{v.nd.t.rests}</div></>) : null}{" "}{v.nd.t.hasAddUp ? (<>
                        <div style={css(`font-size: 13px; line-height: 18px; color: ${v.nd.t.addFg}`)}>{v.nd.t.addUp}</div></>) : null}{" "}
                      <details>
                        <summary style={{"cursor": "pointer", "fontSize": "12px", "color": "#4A5058"}}>{"How pace works"}</summary>
                        <div style={{"marginTop": "4px", "fontSize": "12px", "lineHeight": "17px", "color": "#2B3038"}}>{"The dashed line assumes even progress from where the target started. It isn't a forecast."}</div></details>{" "}</>) : null}{" "}{v.nd.t.pending ? (<>
                      <div style={{"fontSize": "13px", "lineHeight": "18px", "color": "#2B3038"}}>
                        <span style={{"fontWeight": "600"}}>{"Proposed:"}</span>{" "}{v.nd.t.pendText}</div></>) : null}{" "}</section></>) : null}{" "}{v.nd.hasInits ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                    <h2 className="lb">{"Initiatives"}</h2>{" "}{(v.nd.initGroups || []).map((g, gI) => (<Fragment key={gI}>{" "}
                      <div style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
                        <span style={{"fontSize": "12px", "fontWeight": "600", "color": "#4A5058"}}>{g.label}</span>{" "}{(g.items || []).map((i, iI) => (<Fragment key={iI}>{" "}
                          <div title={i.aim} style={{"display": "flex", "flexDirection": "column", "gap": "2px"}}>{" "}
                            <div style={{"display": "flex", "alignItems": "baseline", "justifyContent": "space-between", "gap": "8px"}}>
                              <span style={{"fontSize": "13px", "lineHeight": "18px", "fontWeight": "600"}}>{i.name}</span>
                              <a href="#" style={{"flex": "none", "display": "inline-flex", "alignItems": "center", "gap": "4px", "fontSize": "12px"}} onClick={pd()}>{i.link}
                                <svg aria-hidden="true" width="9" height="9" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                                  <path d="M4.5 2.5h5v5M9.5 2.5l-7 7"></path></svg></a></div>{" "}
                            <span style={{"fontSize": "12px", "lineHeight": "16px", "color": "#5B616B"}}>{i.stateLine}{i.hasDone ? (<>
                                <span style={{"color": "#16181D", "fontWeight": "600"}}>{" · Delivered"}</span></>) : null}{i.pend ? (<>
                                <span style={{"color": "#4A5058", "fontWeight": "600"}}>{" · Proposed"}</span></>) : null}</span>{" "}</div>{" "}</Fragment>))}{" "}</div>{" "}</Fragment>))}{" "}</section></>) : null}{" "}{v.hasQs ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                    <h2 className="lb">{"Questions"}</h2>{" "}{(v.qsList || []).map((qq, qqI) => (<Fragment key={qqI}>{" "}
                      <a href="#/agenda" style={{"display": "flex", "gap": "10px", "color": "#16181D", "textDecoration": "none"}}>{" "}
                        <span className="mono" style={{"flex": "none", "width": "24px", "fontSize": "12px", "lineHeight": "18px", "fontWeight": "500", "color": "#5B616B"}}>{qq.q}</span>{" "}
                        <span style={css(`flex: 1; min-width: 0; font-size: 13px; line-height: 18px; color: ${qq.tfg}`)}>{qq.text}</span>{" "}
                        <span className="cp" style={css(`align-self: flex-start; color: ${qq.sfg}; background: ${qq.sbg}; border-color: ${qq.sbd}`)}>{qq.state}</span>{" "}</a>{" "}</Fragment>))}{" "}</section></>) : null}{" "}
                <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                  <h2 className="lb">{"Definition"}</h2>{" "}
                  <div style={{"display": "grid", "gridTemplateColumns": "96px 1fr", "gap": "8px 12px", "fontSize": "13px", "lineHeight": "18px"}}>{" "}
                    <span style={{"color": "#5B616B"}}>{"Owner"}</span>
                    <span>{v.nd.owner}</span>{" "}
                    <span style={{"color": "#5B616B"}}>{"Grain"}</span>
                    <span>{v.nd.grain}</span>{" "}</div>{" "}{v.nd.measured ? (<>
                    <details>
                      <summary style={{"cursor": "pointer", "fontSize": "12px", "color": "#4A5058"}}>{"Technical definition"}</summary>
                      <div style={{"marginTop": "8px", "display": "flex", "flexDirection": "column", "gap": "6px"}}>
                        <pre className="code">{v.nd.yaml}</pre>
                        <span style={{"fontSize": "12px", "lineHeight": "17px", "color": "#4A5058"}}>{"From "}
                          <span className="mono" style={{"color": "#16181D"}}>{v.nd.tables}</span>{", through "}
                          <span className="mono" style={{"color": "#16181D"}}>{v.nd.model}</span>{"."}</span></div></details></>) : null}{" "}{v.nd.notMeasured ? (<>
                    <span style={{"fontSize": "13px", "lineHeight": "18px", "color": "#2B3038"}}>{"No metric yet. Needs "}{v.nd.needs}{"."}</span></>) : null}{" "}</section>{" "}
                <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                  <details>
                    <summary style={{"cursor": "pointer", "fontSize": "11px", "lineHeight": "14px", "fontWeight": "600", "letterSpacing": ".06em", "textTransform": "uppercase", "color": "#5B616B"}}>{"History · "}{v.histN}</summary>{" "}
                    <div style={{"marginTop": "8px", "display": "flex", "flexDirection": "column"}}>{" "}{(v.log || []).map((l, lI) => (<Fragment key={lI}>{" "}
                        <div style={css(`display: grid; grid-template-columns: 84px 1fr; gap: 10px; padding: 8px 0; border-top: 1px solid #ECEEF1; font-size: 12px; line-height: 17px; color: ${l.fc}`)}>{" "}
                          <button style={{"alignSelf": "start", "padding": "0", "border": "none", "background": "none", "font": "inherit", "color": "inherit", "cursor": "pointer", "textAlign": "left", "whiteSpace": "nowrap"}} onClick={l.jump}>{l.date}</button>{" "}
                          <span style={{"display": "flex", "flexDirection": "column", "gap": "2px"}}>
                            <span>
                              <span style={{"fontWeight": "600"}}>{l.type}</span>{" · "}{l.text}</span>
                            <span style={{"color": "#5B616B"}}>{l.who}</span></span>{" "}</div>{" "}</Fragment>))}{" "}</div>{" "}</details>{" "}</section>{" "}</div>{" "}</div>{" "}</div></>) : null}{" "}{v.isDrv ? (<>
          <div style={{"display": "flex", "flexDirection": "column", "gap": "20px"}}>{" "}
            <div style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
              <button style={{"alignSelf": "flex-start", "padding": "0", "border": "none", "background": "none", "fontFamily": "inherit", "fontSize": "13px", "fontWeight": "500", "color": "#1B48B0", "cursor": "pointer"}} onClick={v.goBack}>{"← "}{v.backLabel}</button>{" "}
              <div style={{"display": "flex", "alignItems": "center", "flexWrap": "wrap", "gap": "8px 10px"}}>{" "}
                <span className="mono" style={{"fontSize": "18px", "fontWeight": "500", "color": "#5B616B"}}>{v.lk.name}</span>{" "}
                <h1 style={{"margin": "0", "fontSize": "24px", "lineHeight": "30px", "fontWeight": "700"}}>
                  <button style={{"padding": "0", "textAlign": "left", "border": "none", "background": "none", "font": "inherit", "color": "inherit", "cursor": "pointer"}} onClick={v.lk.goFrom}>{v.lk.fromName}</button>{" → "}
                  <button style={{"padding": "0", "textAlign": "left", "border": "none", "background": "none", "font": "inherit", "color": "inherit", "cursor": "pointer"}} onClick={v.lk.goTo}>{v.lk.toName}</button></h1>{" "}
                <span className="cp" style={css(`flex: none; color: ${v.lk.c.fg}; background: ${v.lk.c.bg}; border-color: ${v.lk.c.bd}`)}>{v.lk.c.hasDots ? (<>
                    <span className="ds">{(v.lk.c.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                        <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{v.lk.c.label}</span>{" "}</div>{" "}
              <p style={{"margin": "0", "maxWidth": "720px", "fontSize": "14px", "lineHeight": "21px", "color": "#2B3038"}}>{v.lk.stmt}</p>{" "}</div>{" "}
            <div style={{"display": "grid", "gridTemplateColumns": "minmax(0, 1fr) 380px", "gap": "20px", "alignItems": "start"}}>{" "}
              <div style={{"display": "flex", "flexDirection": "column", "gap": "16px"}}>{" "}{v.drvMissing ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>
                    <span style={{"fontSize": "13px", "color": "#5B616B"}}>{"Not in the tree at this date."}</span></section></>) : null}{" "}{v.lk.hasProposal ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px", "borderStyle": "dashed", "borderColor": "#B9BEC6"}}>{" "}
                    <h2 className="lb">{"Proposed"}</h2>{" "}
                    <span style={{"fontSize": "13px", "lineHeight": "19px"}}>{v.lk.proposal}</span>{" "}
                    <span style={{"fontSize": "12px", "color": "#5B616B"}}>{v.lk.proposalBy}</span>{" "}</section></>) : null}{" "}{v.lk.hasLadder ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                    <h2 className="lb">{"Evidence"}</h2>{" "}
                    <div style={{"display": "grid", "gridTemplateColumns": "repeat(4, minmax(0, 1fr))", "gap": "4px"}}>{(v.lk.ladder || []).map((r, rI) => (<Fragment key={rI}>
                        <div style={{"display": "flex", "flexDirection": "column", "gap": "4px"}}>
                          <span style={css(`display: block; height: 8px; border-radius: 4px; background: ${r.bg}`)}></span>
                          <span style={css(`font-size: 11px; line-height: 14px; font-weight: ${r.fw}; color: ${r.fg}`)}>{r.label}</span></div></Fragment>))}</div>{" "}</section></>) : null}{" "}{v.hasResearch ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                    <h2 className="lb">{"Research"}</h2>{" "}{(v.lk.research || []).map((x, xI) => (<Fragment key={xI}>{" "}
                      <div style={{"display": "flex", "flexDirection": "column", "gap": "3px", "paddingTop": "10px", "borderTop": "1px solid #ECEEF1"}}>{" "}
                        <div style={{"display": "flex", "flexWrap": "wrap", "alignItems": "flex-start", "gap": "4px 8px"}}>
                          <span className="cp" style={css(`flex: none; color: ${x.c.fg}; background: ${x.c.bg}; border-color: ${x.c.bd}`)}>{x.c.hasDots ? (<>
                              <span className="ds">{(x.c.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                                  <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{x.c.label}</span>
                          <span style={{"flex": "1 1 220px", "minWidth": "0", "fontSize": "13px", "lineHeight": "19px"}}>{x.finding}{x.pending ? (<>
                              <span style={{"color": "#4A5058", "fontWeight": "600"}}>{" · Proposed"}</span></>) : null}</span></div>{" "}
                        <details>
                          <summary style={{"cursor": "pointer", "fontSize": "12px", "color": "#4A5058"}}>{"Method"}</summary>
                          <div style={{"marginTop": "4px", "display": "flex", "flexDirection": "column", "gap": "3px", "fontSize": "12px", "lineHeight": "17px", "color": "#2B3038"}}>
                            <span>{x.method}{". "}{x.how}</span>
                            <span>{x.effect}</span>
                            <span>{"Sample: "}{x.sample}</span>{x.hasHeld ? (<>
                              <span style={{"display": "flex", "flexWrap": "wrap", "alignItems": "center", "gap": "4px"}}>{"Holding fixed: "}{(x.held || []).map((hf, hfI) => (<Fragment key={hfI}>{hf.isNode ? (<span>
                                    <button style={{"padding": "0", "border": "none", "background": "none", "font": "inherit", "color": "#1B48B0", "cursor": "pointer", "textDecoration": "underline"}} onClick={hf.go}>{hf.label}</button>{hf.sep}</span>) : null}{hf.notNode ? (<>
                                    <span>{hf.label}{hf.sep}</span></>) : null}</Fragment>))}</span></>) : null}{x.hasCaveat ? (<>
                              <span>{x.caveat}</span></>) : null}{x.hasReplaces ? (<>
                              <span>{x.replaces}</span></>) : null}
                            <span style={{"color": "#5B616B"}}>
                              <span className="mono">{x.id}</span>{" · "}{x.by}</span>
                            <a href="#" style={{"display": "inline-flex", "alignItems": "center", "gap": "5px"}} onClick={pd()}>{x.link}
                              <svg aria-hidden="true" width="9" height="9" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                                <path d="M4.5 2.5h5v5M9.5 2.5l-7 7"></path></svg></a></div></details>{" "}</div>{" "}</Fragment>))}{" "}</section></>) : null}{" "}{v.lk.hasPlanned ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                    <h2 className="lb">{"Planned research"}</h2>{" "}{(v.lk.planned || []).map((pl, plI) => (<Fragment key={plI}>
                      <div style={{"display": "flex", "flexDirection": "column", "gap": "2px"}}>
                        <span style={{"fontSize": "13px", "lineHeight": "18px", "fontWeight": "600"}}>{pl.what}</span>
                        <span style={{"fontSize": "12px", "lineHeight": "16px", "color": "#5B616B"}}>{pl.who}{" · "}{pl.when}</span></div></Fragment>))}{" "}</section></>) : null}{" "}</div>{" "}
              <div style={{"display": "flex", "flexDirection": "column", "gap": "16px"}}>{" "}{v.showRests ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                    <h2 className="lb">{"Rests on it"}</h2>{" "}{v.lk.hasRT ? (<>
                      <div style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>
                        <span style={{"fontSize": "12px", "fontWeight": "600", "color": "#4A5058"}}>{"Targets"}</span>{(v.lk.rTargets || []).map((x, xI) => (<Fragment key={xI}>
                          <button style={{"display": "flex", "flexDirection": "column", "gap": "2px", "padding": "0", "border": "none", "background": "none", "textAlign": "left", "fontFamily": "inherit", "cursor": "pointer"}} onClick={x.go}>
                            <span style={css(`font-size: 13px; line-height: 18px; font-weight: 600; color: ${x.fg}`)}>{x.warn ? (<>
                                <span role="img" aria-label={x.note} title={x.note} style={{"marginRight": "5px"}}>{"⚠"}</span></>) : null}{x.label}</span>
                            <span style={css(`font-size: 12px; line-height: 16px; color: ${x.fg}`)}>{x.text}</span></button></Fragment>))}</div></>) : null}{" "}{v.lk.hasRI ? (<>
                      <div style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>
                        <span style={{"fontSize": "12px", "fontWeight": "600", "color": "#4A5058"}}>{"Initiatives"}</span>{(v.lk.rInits || []).map((x, xI) => (<Fragment key={xI}>
                          <div style={{"display": "flex", "flexDirection": "column", "gap": "2px"}}>
                            <span style={css(`font-size: 13px; line-height: 18px; font-weight: 600; color: ${x.fg}`)}>{x.warn ? (<>
                                <span role="img" aria-label={x.note} title={x.note} style={{"marginRight": "5px"}}>{"⚠"}</span></>) : null}{x.label}</span>
                            <span style={css(`font-size: 12px; line-height: 16px; color: ${x.fg}`)}>{x.text}</span></div></Fragment>))}</div></>) : null}{" "}</section></>) : null}{" "}{v.hasQs ? (<>
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                    <h2 className="lb">{"Questions"}</h2>{" "}{(v.qsList || []).map((qq, qqI) => (<Fragment key={qqI}>{" "}
                      <a href="#/agenda" style={{"display": "flex", "gap": "10px", "color": "#16181D", "textDecoration": "none"}}>{" "}
                        <span className="mono" style={{"flex": "none", "width": "24px", "fontSize": "12px", "lineHeight": "18px", "fontWeight": "500", "color": "#5B616B"}}>{qq.q}</span>{" "}
                        <span style={css(`flex: 1; min-width: 0; font-size: 13px; line-height: 18px; color: ${qq.tfg}`)}>{qq.text}</span>{" "}
                        <span className="cp" style={css(`align-self: flex-start; color: ${qq.sfg}; background: ${qq.sbg}; border-color: ${qq.sbd}`)}>{qq.state}</span>{" "}</a>{" "}</Fragment>))}{" "}</section></>) : null}{" "}
                <section style={{"display": "flex", "flexDirection": "column", "gap": "12px", "padding": "16px 18px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px"}}>{" "}
                  <details>
                    <summary style={{"cursor": "pointer", "fontSize": "11px", "lineHeight": "14px", "fontWeight": "600", "letterSpacing": ".06em", "textTransform": "uppercase", "color": "#5B616B"}}>{"History · "}{v.histN}</summary>{" "}
                    <div style={{"marginTop": "8px", "display": "flex", "flexDirection": "column"}}>{" "}{(v.log || []).map((l, lI) => (<Fragment key={lI}>{" "}
                        <div style={css(`display: grid; grid-template-columns: 84px 1fr; gap: 10px; padding: 8px 0; border-top: 1px solid #ECEEF1; font-size: 12px; line-height: 17px; color: ${l.fc}`)}>{" "}
                          <button style={{"alignSelf": "start", "padding": "0", "border": "none", "background": "none", "font": "inherit", "color": "inherit", "cursor": "pointer", "textAlign": "left", "whiteSpace": "nowrap"}} onClick={l.jump}>{l.date}</button>{" "}
                          <span style={{"display": "flex", "flexDirection": "column", "gap": "2px"}}>
                            <span>
                              <span style={{"fontWeight": "600"}}>{l.type}</span>{" · "}{l.text}</span>
                            <span style={{"color": "#5B616B"}}>{l.who}</span></span>{" "}</div>{" "}</Fragment>))}{" "}</div>{" "}</details>{" "}</section>{" "}</div>{" "}</div>{" "}</div></>) : null}{" "}</main>{" "}</div>
  );
}
