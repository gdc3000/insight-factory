// Generated from the approved v6 mockup markup, then edited by hand.
import { Fragment } from 'react';
import { css, pd } from '../ui.js';
import { COMPANY } from '../model/load.js';

export default function AgendaPhone({ v }) {
  return (
    <div style={{"position": "relative", "width": "100%", "height": "100dvh", "display": "flex", "flexDirection": "column", "background": "#F4F5F7", "fontFamily": "Inter, system-ui, sans-serif", "fontSize": "14px", "color": "#16181D", "overflow": "hidden"}} className="ph">{" "}
      <header style={{"height": "60px", "flex": "none", "boxSizing": "border-box", "display": "flex", "alignItems": "center", "gap": "10px", "padding": "0 16px", "background": "#FFFFFF", "borderBottom": "1px solid #E3E5E9"}}>{" "}
        <svg aria-hidden="true" width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="#16181D" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="11" cy="4.5" r="2.5"></circle>
          <circle cx="4.5" cy="17.5" r="2.5"></circle>
          <circle cx="17.5" cy="17.5" r="2.5"></circle>
          <path d="M11 7v4M11 11H4.5v4M11 11h6.5v4"></path></svg>{" "}
        <span style={{"position": "absolute", "width": "1px", "height": "1px", "overflow": "hidden", "clip": "rect(0 0 0 0)", "whiteSpace": "nowrap"}}>{"Insight Factory"}</span>{" "}
        <div style={{"flex": "1"}}></div>{" "}
        <nav aria-label="Views" style={{"display": "flex", "padding": "2px", "borderRadius": "10px", "background": "#EEF0F3"}}>{" "}
          <a href="#/" style={{"display": "flex", "alignItems": "center", "height": "40px", "padding": "0 9px", "borderRadius": "8px", "fontSize": "13px", "textDecoration": "none", "whiteSpace": "nowrap", "background": "transparent", "boxShadow": "none", "fontWeight": "500", "color": "#4A5058"}}>{"Tree"}</a>{" "}
          <a href="#/metrics" style={{"display": "flex", "alignItems": "center", "height": "40px", "padding": "0 9px", "borderRadius": "8px", "fontSize": "13px", "textDecoration": "none", "whiteSpace": "nowrap", "background": "transparent", "boxShadow": "none", "fontWeight": "500", "color": "#4A5058"}}>{"Metrics"}</a>{" "}
          <a href="#/drivers" style={{"display": "flex", "alignItems": "center", "height": "40px", "padding": "0 9px", "borderRadius": "8px", "fontSize": "13px", "textDecoration": "none", "whiteSpace": "nowrap", "background": "transparent", "boxShadow": "none", "fontWeight": "500", "color": "#4A5058"}}>{"Drivers"}</a>{" "}
          <a href="#/agenda" aria-current="page" style={{"display": "flex", "alignItems": "center", "height": "40px", "padding": "0 9px", "borderRadius": "8px", "fontSize": "13px", "textDecoration": "none", "whiteSpace": "nowrap", "background": "#FFFFFF", "boxShadow": "0 1px 2px rgba(22,24,29,.1)", "fontWeight": "600", "color": "#16181D"}}>{"Learning agenda"}</a>{" "}</nav>{" "}</header>{" "}
      <main style={{"flex": "1", "minHeight": "0", "overflowY": "auto", "display": "flex", "flexDirection": "column", "gap": "12px", "padding": "12px 16px 16px"}}>{" "}
        <div style={{"display": "flex", "alignItems": "center", "gap": "8px", "fontSize": "13px", "lineHeight": "16px"}}>
          <span style={{"fontWeight": "600"}}>{COMPANY.name}</span>
          <span style={{"display": "inline-flex", "alignItems": "center", "height": "20px", "padding": "0 8px", "borderRadius": "10px", "background": "#E9EBEE", "fontSize": "11px", "fontWeight": "500", "color": "#4A5058"}}>{COMPANY.chip}</span></div>{" "}
        <div style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
          <button aria-haspopup="listbox" aria-expanded={v.asOpen} style={{"display": "flex", "alignItems": "center", "gap": "8px", "height": "44px", "padding": "0 14px", "boxSizing": "border-box", "border": "1px solid #D5D8DE", "borderRadius": "10px", "background": "#FFFFFF", "fontFamily": "inherit", "fontSize": "14px", "color": "#16181D", "cursor": "pointer"}} onClick={v.toggleAsOf}>
            <span style={{"color": "#5B616B"}}>{"As of"}</span>
            <span style={{"fontWeight": "600"}}>{v.asLabel}</span>
            <span style={{"flex": "1"}}></span>
            <svg aria-hidden="true" width="12" height="12" viewBox="0 0 12 12" fill="none" stroke="#5B616B" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">
              <path d="M3 4.5l3 3 3-3"></path></svg></button>{" "}{v.asOpen ? (<>{" "}
            <div role="listbox" aria-label="As of" style={{"padding": "6px", "background": "#FFFFFF", "border": "1px solid #E3E5E9", "borderRadius": "12px", "display": "flex", "flexDirection": "column", "gap": "2px"}}>{" "}{(v.asOfGroups || []).map((g, gI) => (<Fragment key={gI}>{" "}
                <div style={{"padding": "8px 10px 4px", "fontSize": "11px", "lineHeight": "14px", "fontWeight": "600", "letterSpacing": "0.06em", "textTransform": "uppercase", "color": "#5B616B"}}>{g.label}</div>{" "}{(g.items || []).map((o, oI) => (<Fragment key={oI}>{" "}
                  <button role="option" aria-selected={o.on} style={css(`display: flex; flex-direction: column; gap: 4px; width: 100%; min-height: 44px; padding: 8px 10px; box-sizing: border-box; border: none; border-radius: 6px; background: ${o.bg}; text-align: left; font-family: inherit; cursor: pointer; color: #16181D`)} onClick={o.pick}>
                    <span style={{"display": "flex", "alignItems": "center", "gap": "8px", "fontSize": "12px", "lineHeight": "16px", "color": "#5B616B"}}>{o.date}{o.isReview ? (<>
                        <span style={{"height": "18px", "padding": "0 6px", "display": "inline-flex", "alignItems": "center", "border": "1px solid #16181D", "borderRadius": "9px", "fontSize": "10.5px", "fontWeight": "600", "color": "#16181D"}}>{"Leadership review"}</span></>) : null}</span>
                    <span style={css(`font-size: 14px; line-height: 19px; font-weight: ${o.fw}`)}>{o.title}</span></button>{" "}</Fragment>))}{" "}</Fragment>))}{" "}</div>{" "}</>) : null}{" "}</div>{" "}
        <div style={{"display": "flex", "flexDirection": "column", "gap": "16px"}}>{" "}
          <label style={{"display": "flex", "alignItems": "center", "gap": "8px", "height": "44px", "boxSizing": "border-box", "padding": "0 12px", "background": "#FFFFFF", "border": "1px solid #D5D8DE", "borderRadius": "10px"}}>{" "}
            <svg aria-hidden="true" width="16" height="16" viewBox="0 0 16 16" fill="none" stroke="#5B616B" strokeWidth="1.6" strokeLinecap="round">
              <circle cx="7" cy="7" r="5"></circle>
              <path d="M11 11l3.5 3.5"></path></svg>{" "}
            <span className="sr">{"Find a question"}</span>{" "}
            <input type="search" value={v.find} placeholder="Find a question" style={{"flex": "1", "minWidth": "0", "border": "none", "outline": "none", "background": "transparent", "fontFamily": "inherit", "fontSize": "16px", "color": "#16181D"}} onChange={v.onFind} />{" "}</label>{" "}{v.noMatch ? (<>
            <div style={{"padding": "8px 0", "fontSize": "14px", "color": "#5B616B"}}>{"No question matches."}</div></>) : null}{" "}{v.hasOpen ? (<>{" "}
            <section style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
              <h2 className="lb">{"Open · "}{v.openCount}</h2>{" "}
              <div role="list" style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}{(v.openRows || []).map((r, rI) => (<Fragment key={rI}>{" "}
                  <button role="listitem" style={css(`display: flex; flex-direction: column; gap: 6px; width: 100%; padding: 12px 14px; box-sizing: border-box; background: #FFFFFF; border: 1px solid ${r.bd}; box-shadow: ${r.ring}; border-radius: 10px; text-align: left; font-family: inherit; color: #16181D; cursor: pointer`)} onClick={r.pick}>{" "}
                    <span style={{"display": "flex", "flexWrap": "wrap", "alignItems": "baseline", "gap": "6px 10px", "width": "100%"}}>
                      <span className="mono" style={{"flex": "none", "fontSize": "12px", "fontWeight": "500", "color": "#5B616B"}}>{r.q}</span>
                      <span style={{"flex": "1 1 80%", "minWidth": "0", "fontSize": "14px", "lineHeight": "20px", "fontWeight": "600"}}>{r.text}</span>
                      <span style={{"flex": "none", "display": "flex", "alignItems": "center", "gap": "6px"}}>{r.chain ? (<>
                          <span className="cp" style={{"color": "#16181D", "background": "#FFFFFF", "borderColor": "#16181D"}}>{"Biggest gap"}</span></>) : null}
                        <span className="cp" style={css(`flex: none; color: ${r.st.fg}; background: ${r.st.bg}; border-color: ${r.st.bd}`)}>{r.st.hasDots ? (<>
                            <span className="ds">{(r.st.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                                <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{r.st.label}</span></span></span>{" "}</button>{" "}</Fragment>))}{" "}</div>{" "}</section>{" "}</>) : null}{" "}{v.hasDone ? (<>{" "}
            <section style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
              <h2 className="lb">{"Answered · "}{v.doneCount}</h2>{" "}
              <div role="list" style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}{(v.doneRows || []).map((r, rI) => (<Fragment key={rI}>{" "}
                  <button role="listitem" style={css(`display: flex; flex-direction: column; gap: 6px; width: 100%; padding: 12px 14px; box-sizing: border-box; background: #FFFFFF; border: 1px solid ${r.bd}; box-shadow: ${r.ring}; border-radius: 10px; text-align: left; font-family: inherit; color: #16181D; cursor: pointer`)} onClick={r.pick}>{" "}
                    <span style={{"display": "flex", "flexWrap": "wrap", "alignItems": "baseline", "gap": "6px 10px", "width": "100%"}}>
                      <span className="mono" style={{"flex": "none", "fontSize": "12px", "fontWeight": "500", "color": "#5B616B"}}>{r.q}</span>
                      <span style={{"flex": "1 1 80%", "minWidth": "0", "fontSize": "14px", "lineHeight": "20px", "fontWeight": "600"}}>{r.text}</span>
                      <span style={{"flex": "none", "display": "flex", "alignItems": "center", "gap": "6px"}}>{r.chain ? (<>
                          <span className="cp" style={{"color": "#16181D", "background": "#FFFFFF", "borderColor": "#16181D"}}>{"Biggest gap"}</span></>) : null}
                        <span className="cp" style={css(`flex: none; color: ${r.st.fg}; background: ${r.st.bg}; border-color: ${r.st.bd}`)}>{r.st.hasDots ? (<>
                            <span className="ds">{(r.st.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                                <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{r.st.label}</span></span></span>{" "}</button>{" "}</Fragment>))}{" "}</div>{" "}</section>{" "}</>) : null}{" "}</div>{" "}</main>{" "}{v.sheetOn ? (<>{" "}
        <section aria-label="Details" style={{"position": "absolute", "left": "0", "right": "0", "bottom": "0", "height": "600px", "display": "flex", "flexDirection": "column", "background": "#FFFFFF", "borderRadius": "16px 16px 0 0", "boxShadow": "0 -8px 24px rgba(22,24,29,.16)"}}>{" "}
          <div style={{"flex": "none", "position": "relative", "height": "28px"}}>{" "}
            <span aria-hidden="true" style={{"position": "absolute", "left": "50%", "top": "8px", "width": "36px", "height": "4px", "marginLeft": "-18px", "borderRadius": "2px", "background": "#D5D8DE"}}></span>{" "}
            <button aria-label="Close" style={{"position": "absolute", "right": "8px", "top": "2px", "width": "40px", "height": "40px", "padding": "0", "border": "none", "background": "none", "cursor": "pointer", "fontSize": "20px", "lineHeight": "40px", "color": "#4A5058"}} onClick={v.closeSheet}>{"×"}</button>{" "}</div>{" "}
          <div style={{"flex": "1", "minHeight": "0", "overflowY": "auto", "boxSizing": "border-box", "padding": "4px 16px 24px", "display": "flex", "flexDirection": "column", "gap": "14px"}}>{" "}{v.hasBack ? (<>
              <button style={{"alignSelf": "flex-start", "padding": "0", "border": "none", "background": "none", "font": "inherit", "cursor": "pointer", "textAlign": "left", "fontSize": "13px", "fontWeight": "500", "color": "#1B48B0"}} onClick={v.goBack}>{"← "}{v.backLabel}</button></>) : null}{" "}{v.isQ ? (<>{" "}
              <div style={{"flex": "none", "display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
                <div style={{"display": "flex", "alignItems": "center", "justifyContent": "space-between", "gap": "8px"}}>
                  <span className="mono" style={{"fontSize": "13px", "fontWeight": "500", "color": "#5B616B"}}>{v.qd.q}</span>
                  <span className="cp" style={css(`color: ${v.qd.sfg}; background: ${v.qd.sbg}; border-color: ${v.qd.sbd}`)}>{v.qd.state}</span></div>{" "}
                <h1 style={{"margin": "0", "fontSize": "16px", "lineHeight": "22px", "fontWeight": "600"}}>{v.qd.text}</h1>{" "}
                <span style={{"fontSize": "12px", "lineHeight": "16px", "color": "#5B616B"}}>{v.qd.asked}</span>{" "}{v.qd.hasTags ? (<>
                  <span style={{"display": "flex", "flexWrap": "wrap", "alignItems": "center", "gap": "6px"}}>{v.qd.chain ? (<>
                      <span className="cp" style={{"color": "#16181D", "background": "#FFFFFF", "borderColor": "#16181D"}}>{"Biggest gap"}</span></>) : null}{v.qd.hasRank ? (<>
                      <span className="cp" style={{"color": "#1B48B0", "background": "#FFFFFF", "borderColor": "#C5D4F5"}}>{v.qd.rank}</span></>) : null}{(v.qd.tags || []).map((fl, flI) => (<Fragment key={flI}>
                      <span className="cp" style={{"color": "#3D4350", "background": "#F2F3F5", "borderColor": "#E3E5E9"}}>{fl.f}</span></Fragment>))}</span></>) : null}{" "}</div>{" "}{v.qd.hasAnswer ? (<>{" "}
                <section style={{"display": "flex", "flexDirection": "column", "gap": "8px", "padding": "12px", "background": "#F7F8FA", "borderRadius": "8px"}}>{" "}
                  <div style={{"display": "flex", "alignItems": "center", "justifyContent": "space-between", "gap": "8px"}}>
                    <h2 className="lb">{"Answer"}</h2>
                    <span className="cp" style={css(`flex: none; color: ${v.qd.s.fg}; background: ${v.qd.s.bg}; border-color: ${v.qd.s.bd}`)}>{v.qd.s.hasDots ? (<>
                        <span className="ds">{(v.qd.s.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                            <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{v.qd.s.label}</span></div>{" "}
                  <p style={{"margin": "0", "fontSize": "14px", "lineHeight": "20px"}}>{v.qd.answer}</p>{" "}</section>{" "}</>) : null}{" "}
              <section style={{"display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                <h2 className="lb">{"About"}</h2>{" "}{(v.qd.about || []).map((ab, abI) => (<Fragment key={abI}>{" "}{ab.live ? (<>
                    <button style={{"display": "flex", "alignItems": "baseline", "gap": "8px", "padding": "0", "border": "none", "background": "none", "font": "inherit", "cursor": "pointer", "textAlign": "left", "fontSize": "13px", "lineHeight": "18px", "color": "#1B48B0"}} onClick={ab.go}>
                      <span className="mono" style={{"flex": "none", "fontSize": "12px", "fontWeight": "500"}}>{ab.code}</span>
                      <span>{ab.label}</span></button></>) : null}{" "}{ab.dead ? (<>
                    <div style={{"display": "flex", "alignItems": "baseline", "gap": "8px", "fontSize": "13px", "lineHeight": "18px", "color": "#4A5058"}}>
                      <span className="mono" style={{"flex": "none", "fontSize": "12px", "fontWeight": "500"}}>{ab.code}</span>
                      <span>{ab.label}</span></div></>) : null}{" "}</Fragment>))}{" "}</section>{" "}
              <section style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
                <h2 className="lb">{"Research"}</h2>{" "}{(v.qd.research || []).map((x, xI) => (<Fragment key={xI}>{" "}
                  <div style={{"display": "flex", "flexDirection": "column", "gap": "5px", "padding": "10px 12px", "border": "1px solid #E3E5E9", "borderRadius": "8px"}}>{" "}
                    <div style={{"display": "flex", "alignItems": "center", "justifyContent": "space-between", "gap": "8px"}}>
                      <span className="cp" style={css(`color: ${x.c.fg}; background: ${x.c.bg}; border-color: ${x.c.bd}`)}>{x.c.hasDots ? (<>
                          <span className="ds">{(x.c.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                              <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{x.c.label}</span>
                      <span className="mono" style={{"fontSize": "12px", "color": "#5B616B"}}>{x.drv}{" · "}{x.id}</span></div>{" "}
                    <div style={{"fontSize": "13px", "lineHeight": "18px", "fontWeight": "600"}}>{x.finding}</div>{" "}{x.pending ? (<>
                      <div style={{"fontSize": "12px", "lineHeight": "16px", "fontWeight": "600", "color": "#4A5058"}}>{"Proposed"}</div></>) : null}{" "}
                    <details>
                      <summary style={{"cursor": "pointer", "fontSize": "12px", "color": "#4A5058"}}>{"Method"}</summary>
                      <div style={{"marginTop": "4px", "display": "flex", "flexDirection": "column", "gap": "2px", "fontSize": "12px", "lineHeight": "17px", "color": "#2B3038"}}>
                        <span>{x.method}{". "}{x.how}</span>
                        <span>{x.effect}</span>{x.hasCaveat ? (<>
                          <span>{x.caveat}</span></>) : null}
                        <span>{"Sample: "}{x.sample}</span>{x.hasHeld ? (<>
                          <span>{"Held fixed: "}{(x.held || []).map((hf, hfI) => (<Fragment key={hfI}>{hf.isNode ? (<>
                                <button style={{"padding": "0", "border": "none", "background": "none", "font": "inherit", "color": "#1B48B0", "cursor": "pointer"}} onClick={hf.go}>{hf.label}</button></>) : null}{hf.notNode ? (<>{hf.label}</>) : null}</Fragment>))}</span></>) : null}{x.hasReplaces ? (<>
                          <span>{x.replaces}</span></>) : null}
                        <span style={{"color": "#5B616B"}}>{x.by}</span>
                        <a href="#" style={{"display": "inline-flex", "alignItems": "center", "gap": "5px", "fontSize": "12px"}} onClick={pd()}>{x.link}
                          <svg aria-hidden="true" width="9" height="9" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                            <path d="M4.5 2.5h5v5M9.5 2.5l-7 7"></path></svg></a></div></details>{" "}</div>{" "}</Fragment>))}{" "}{v.qd.noResearch ? (<>
                  <div style={{"fontSize": "13px", "color": "#5B616B"}}>{"No research yet."}</div></>) : null}{" "}</section>{" "}{v.qd.hasPlanned ? (<>{" "}
                <section style={{"display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                  <h2 className="lb">{"Planned research"}</h2>{" "}{(v.qd.planned || []).map((pl, plI) => (<Fragment key={plI}>
                    <div style={{"fontSize": "13px", "lineHeight": "18px"}}>
                      <span style={{"fontWeight": "600"}}>{pl.who}</span>{" · "}{pl.what}
                      <span style={{"color": "#5B616B"}}>{" · "}{pl.when}</span></div></Fragment>))}{" "}</section>{" "}</>) : null}{" "}{v.qd.hasLog ? (<>{" "}
                <details>
                  <summary style={{"cursor": "pointer", "fontSize": "12px", "fontWeight": "600", "letterSpacing": ".04em", "textTransform": "uppercase", "color": "#5B616B"}}>{"History"}</summary>{" "}
                  <div style={{"marginTop": "6px", "display": "flex", "flexDirection": "column"}}>{" "}{(v.qd.log || []).map((l, lI) => (<Fragment key={lI}>{" "}
                      <div style={css(`display: grid; grid-template-columns: 84px 1fr; gap: 10px; padding: 8px 0; border-top: 1px solid #ECEEF1; font-size: 12px; line-height: 17px; color: ${l.fc}`)}>{" "}
                        <button style={{"alignSelf": "start", "padding": "0", "border": "none", "background": "none", "font": "inherit", "color": "inherit", "cursor": "pointer", "textAlign": "left", "whiteSpace": "nowrap"}} onClick={l.jump}>{l.date}</button>{" "}
                        <span style={{"display": "flex", "flexDirection": "column", "gap": "2px"}}>
                          <span>
                            <span style={{"fontWeight": "600"}}>{l.type}</span>{" · "}{l.text}</span>
                          <span style={{"color": "#5B616B"}}>{l.who}</span></span>{" "}</div>{" "}</Fragment>))}{" "}</div>{" "}</details>{" "}</>) : null}{" "}</>) : null}{" "}{v.hasSel ? (<>{" "}{v.selIsNode ? (<>{" "}
                <div style={{"flex": "none", "display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
                  <div style={{"display": "flex", "alignItems": "baseline", "justifyContent": "space-between", "gap": "12px"}}>{" "}
                    <h1 style={{"margin": "0", "fontSize": "16px", "lineHeight": "22px", "fontWeight": "600"}}>
                      <span className="mono" style={{"marginRight": "6px", "fontSize": "14px", "fontWeight": "500", "color": "#5B616B"}}>{v.nd.num}</span>{v.nd.name}</h1>{" "}
                    <span style={{"flex": "none", "fontSize": "13px", "lineHeight": "18px", "color": "#2B3038", "whiteSpace": "nowrap"}}>{v.nd.value}{v.nd.hasCtx ? (<>
                        <span style={{"color": "#5B616B"}}>{" · "}{v.nd.ctx}</span></>) : null}</span>{" "}</div>{" "}{v.nd.hasPace ? (<>{" "}
                    <div style={{"display": "flex", "alignItems": "center", "flexWrap": "wrap", "gap": "4px 8px", "fontSize": "13px", "lineHeight": "18px"}}>
                      <span className="cp" style={css(`color: ${v.nd.pace.fg}; background: ${v.nd.pace.bg}; border-color: ${v.nd.pace.bd}`)}>
                        <span aria-hidden="true" style={{"fontWeight": "700"}}>{v.nd.pace.g}</span>{v.nd.pace.word}</span>
                      <span style={{"fontWeight": "600"}}>{v.nd.pace.short}</span>
                      <span style={{"color": "#5B616B"}}>{v.nd.statusTarget}</span></div>{" "}</>) : null}{" "}
                  <a href={v.pageHref} style={{"alignSelf": "flex-start", "display": "inline-flex", "alignItems": "center", "gap": "4px", "fontSize": "13px", "lineHeight": "18px", "fontWeight": "500"}}>{"Open full page"}
                    <svg aria-hidden="true" width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M4.5 2.5h5v5M9.5 2.5l-7 7"></path></svg></a>{" "}</div>{" "}</>) : null}{" "}{v.ch.measured ? (<>{" "}
                <div style={{"flex": "none", "display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                  <div style={{"display": "flex", "gap": "8px"}}>{" "}
                    <div style={{"position": "relative", "width": "40px", "height": "80px", "flex": "none", "fontSize": "10.5px", "lineHeight": "12px", "color": "#5B616B", "textAlign": "right"}}>{" "}
                      <span style={css(`position: absolute; right: 0; top: ${v.ch.yMaxLab}px`)}>{v.ch.maxLab}</span>{" "}
                      <span style={css(`position: absolute; right: 0; top: ${v.ch.yMinLab}px`)}>{v.ch.minLab}</span>{" "}</div>{" "}
                    <div style={{"flex": "1", "minWidth": "0", "display": "flex", "flexDirection": "column", "gap": "4px"}}>{" "}
                      <div style={{"position": "relative", "height": "80px"}}>{" "}
                        <div style={css(`position: absolute; left: 0; right: 0; top: ${v.ch.yMax}px; height: 1px; background: #E3E5E9`)}></div>{" "}
                        <div style={css(`position: absolute; left: 0; right: 0; top: ${v.ch.yMin}px; height: 1px; background: #E3E5E9`)}></div>{" "}
                        <svg role="img" aria-label={v.ch.alt} viewBox="0 0 1000 80" preserveAspectRatio="none" style={{"position": "absolute", "left": "0", "top": "0", "width": "100%", "height": "80px", "overflow": "visible"}}>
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
                <div style={{"flex": "none", "height": "64px", "boxSizing": "border-box", "display": "flex", "flexDirection": "column", "alignItems": "center", "justifyContent": "center", "gap": "2px", "border": "1px dashed #9AA0A8", "borderRadius": "8px", "background": "#F6F7F9"}}>{" "}
                  <span style={{"fontSize": "13px", "fontWeight": "600"}}>{"No data yet"}</span>{" "}
                  <span style={{"fontSize": "12px", "color": "#4A5058"}}>{"Needs "}{v.ch.needs}</span>{" "}</div>{" "}</>) : null}{" "}{v.selIsLink ? (<>{" "}
                <div style={{"flex": "none", "display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
                  <div style={{"display": "flex", "alignItems": "flex-start", "justifyContent": "space-between", "gap": "12px"}}>{" "}
                    <h1 style={{"margin": "0", "fontSize": "16px", "lineHeight": "22px", "fontWeight": "600"}}>
                      <span className="mono" style={{"marginRight": "6px", "fontSize": "14px", "fontWeight": "500", "color": "#5B616B"}}>{v.lk.name}</span>
                      <button style={{"padding": "0", "textAlign": "left", "border": "none", "background": "none", "font": "inherit", "color": "inherit", "cursor": "pointer", "textDecoration": "underline", "textDecorationColor": "#C9CDD3", "textUnderlineOffset": "3px"}} onClick={v.lk.goFrom}>{v.lk.fromName}</button>{" → "}
                      <button style={{"padding": "0", "textAlign": "left", "border": "none", "background": "none", "font": "inherit", "color": "inherit", "cursor": "pointer", "textDecoration": "underline", "textDecorationColor": "#C9CDD3", "textUnderlineOffset": "3px"}} onClick={v.lk.goTo}>{v.lk.toName}</button></h1>{" "}
                    <span className="cp" style={css(`flex: none; color: ${v.lk.c.fg}; background: ${v.lk.c.bg}; border-color: ${v.lk.c.bd}`)}>{v.lk.c.hasDots ? (<>
                        <span className="ds">{(v.lk.c.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                            <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{v.lk.c.label}</span>{" "}</div>{" "}
                  <a href={v.pageHref} style={{"alignSelf": "flex-start", "display": "inline-flex", "alignItems": "center", "gap": "4px", "fontSize": "13px", "lineHeight": "18px", "fontWeight": "500"}}>{"Open full page"}
                    <svg aria-hidden="true" width="10" height="10" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                      <path d="M4.5 2.5h5v5M9.5 2.5l-7 7"></path></svg></a>{" "}</div>{" "}</>) : null}{" "}
              <div role="tablist" aria-label="Details" style={css(`flex: none; display: flex; justify-content: ${v.tabJust}; gap: ${v.tabGap}; border-bottom: 1px solid #E3E5E9`)}>{" "}{(v.tabs || []).map((tb, tbI) => (<Fragment key={tbI}>
                  <button role="tab" aria-selected={tb.on} style={css(`flex: none; padding: 6px 0 7px; margin-bottom: -1px; border: none; border-bottom: 2px solid ${tb.bd}; background: none; font-size: 12px; line-height: 16px; font-weight: ${tb.fw}; white-space: nowrap; cursor: pointer; color: ${tb.fg}`)} onClick={tb.go}>{tb.label}</button></Fragment>))}{" "}</div>{" "}{v.showNodeEv ? (<>{" "}
                <div style={{"display": "flex", "flexDirection": "column", "gap": "18px"}}>{" "}{(v.nd.moves || []).map((m, mI) => (<Fragment key={mI}>{" "}
                    <div style={{"display": "flex", "flexDirection": "column", "gap": "6px", "padding": "10px 12px", "border": "1px solid #E3E5E9", "borderRadius": "8px"}}>{" "}
                      <div>
                        <span className="cp" style={css(`color: ${m.fg}; background: ${m.bg}; border-color: ${m.bd}`)}>{m.word}</span></div>{" "}
                      <div style={{"fontSize": "13px", "lineHeight": "18px"}}>{m.sentence}</div>{" "}{m.hasFinding ? (<>{" "}
                        <div style={{"display": "flex", "flexDirection": "column", "gap": "3px", "paddingTop": "8px", "borderTop": "1px solid #F0F1F3"}}>{" "}
                          <span style={{"fontSize": "11px", "lineHeight": "14px", "fontWeight": "600", "letterSpacing": "0.06em", "textTransform": "uppercase", "color": "#5B616B"}}>{m.tag}{" · "}
                            <span className="mono" style={{"letterSpacing": "0"}}>{m.rid}</span></span>{" "}
                          <span style={{"fontSize": "13px", "lineHeight": "18px"}}>{m.finding}</span>{" "}
                          <span style={{"fontSize": "12px", "lineHeight": "16px", "color": "#5B616B"}}>{m.by}</span>{" "}</div>{" "}</>) : null}{" "}</div>{" "}</Fragment>))}{" "}{v.nd.hasFormula ? (<>{" "}
                    <section style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
                      <h2 className="lb">{"Formula"}</h2>{" "}
                      <div className="code" style={{"whiteSpace": "normal"}}>{v.nd.formula}</div>{" "}
                      <div style={{"display": "flex", "flexWrap": "wrap", "gap": "6px"}}>{(v.nd.terms || []).map((tm, tmI) => (<Fragment key={tmI}>
                          <button style={{"height": "26px", "padding": "0 10px", "border": "1px solid #D5D8DE", "borderRadius": "13px", "background": "#FFFFFF", "fontFamily": "inherit", "fontSize": "12px", "color": "#16181D", "cursor": "pointer"}} onClick={tm.go}>{tm.label}</button></Fragment>))}</div>{" "}</section>{" "}</>) : null}{" "}{v.nd.hasIns ? (<>{" "}
                    <section style={{"display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                      <h2 className="lb">{"What drives it"}</h2>{" "}{(v.nd.ins || []).map((r, rI) => (<Fragment key={rI}>{" "}
                        <button style={{"display": "flex", "flexDirection": "column", "gap": "4px", "width": "100%", "padding": "9px 12px", "boxSizing": "border-box", "border": "1px solid #E3E5E9", "borderRadius": "8px", "background": "#FFFFFF", "textAlign": "left", "cursor": "pointer", "fontFamily": "inherit", "color": "#16181D"}} onClick={r.go}>{" "}
                          <span style={{"display": "flex", "alignItems": "center", "gap": "8px", "width": "100%"}}>
                            <span className="mono" style={{"flex": "none", "fontSize": "12px", "fontWeight": "500", "color": "#5B616B"}}>{r.name}</span>
                            <span style={{"flex": "1", "minWidth": "0", "fontSize": "13px", "lineHeight": "18px", "fontWeight": "600"}}>{r.other}</span>
                            <span className="cp" style={css(`flex: none; color: ${r.c.fg}; background: ${r.c.bg}; border-color: ${r.c.bd}`)}>{r.c.hasDots ? (<>
                                <span className="ds">{(r.c.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                                    <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{r.c.label}</span></span>{" "}{r.hasLine ? (<>
                            <span style={{"fontSize": "12px", "lineHeight": "17px", "color": "#2B3038"}}>{r.line}</span></>) : null}{" "}</button>{" "}</Fragment>))}{" "}</section>{" "}</>) : null}{" "}{v.nd.hasOuts ? (<>{" "}
                    <section style={{"display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                      <h2 className="lb">{"What it drives"}</h2>{" "}{(v.nd.outs || []).map((r, rI) => (<Fragment key={rI}>{" "}
                        <button style={{"display": "flex", "flexDirection": "column", "gap": "4px", "width": "100%", "padding": "9px 12px", "boxSizing": "border-box", "border": "1px solid #E3E5E9", "borderRadius": "8px", "background": "#FFFFFF", "textAlign": "left", "cursor": "pointer", "fontFamily": "inherit", "color": "#16181D"}} onClick={r.go}>{" "}
                          <span style={{"display": "flex", "alignItems": "center", "gap": "8px", "width": "100%"}}>
                            <span className="mono" style={{"flex": "none", "fontSize": "12px", "fontWeight": "500", "color": "#5B616B"}}>{r.name}</span>
                            <span style={{"flex": "1", "minWidth": "0", "fontSize": "13px", "lineHeight": "18px", "fontWeight": "600"}}>{r.other}</span>
                            <span className="cp" style={css(`flex: none; color: ${r.c.fg}; background: ${r.c.bg}; border-color: ${r.c.bd}`)}>{r.c.hasDots ? (<>
                                <span className="ds">{(r.c.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                                    <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{r.c.label}</span></span>{" "}{r.hasLine ? (<>
                            <span style={{"fontSize": "12px", "lineHeight": "17px", "color": "#2B3038"}}>{r.line}</span></>) : null}{" "}</button>{" "}</Fragment>))}{" "}</section>{" "}</>) : null}{" "}{v.nd.noLinks ? (<>
                    <div style={{"fontSize": "13px", "color": "#5B616B"}}>{"No drivers yet."}</div></>) : null}{" "}</div>{" "}</>) : null}{" "}{v.showTarget ? (<>{" "}
                <div style={{"display": "flex", "flexDirection": "column", "gap": "14px"}}>{" "}{v.nd.t.has ? (<>{" "}
                    <div style={{"display": "grid", "gridTemplateColumns": "92px 1fr", "gap": "8px 12px", "fontSize": "13px", "lineHeight": "18px"}}>{" "}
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
                              <path d="M4.5 2.5h5v5M9.5 2.5l-7 7"></path></svg>
                            <span style={{"color": "#5B616B"}}>{dc.by}</span></a></Fragment>))}</span>{" "}</div>{" "}{v.nd.t.hasRests ? (<>
                      <div style={css(`font-size: 13px; line-height: 18px; font-weight: ${v.nd.t.restsFw}; color: ${v.nd.t.restsFg}`)}>{v.nd.t.rests}</div></>) : null}{" "}{v.nd.t.hasAddUp ? (<>
                      <div style={css(`font-size: 13px; line-height: 18px; color: ${v.nd.t.addFg}`)}>{v.nd.t.addUp}</div></>) : null}{" "}
                    <details>
                      <summary style={{"cursor": "pointer", "fontSize": "12px", "color": "#4A5058"}}>{"How pace works"}</summary>
                      <div style={{"marginTop": "4px", "fontSize": "12px", "lineHeight": "17px", "color": "#2B3038"}}>{"Assumes even progress from where the target started. It isn't a forecast."}</div></details>{" "}</>) : null}{" "}{v.nd.t.pending ? (<>{" "}
                    <section style={{"display": "flex", "flexDirection": "column", "gap": "6px", "padding": "12px", "border": "1px dashed #B9BEC6", "borderRadius": "8px"}}>{" "}
                      <h2 className="lb">{"Proposed"}</h2>{" "}
                      <p style={{"margin": "0", "fontSize": "13px", "lineHeight": "19px", "color": "#2B3038"}}>{v.nd.t.pendText}</p>{" "}</section>{" "}</>) : null}{" "}{v.nd.noT ? (<>
                    <div style={{"fontSize": "13px", "color": "#5B616B"}}>{"No target set."}</div></>) : null}{" "}</div>{" "}</>) : null}{" "}{v.showInits ? (<>{" "}
                <div style={{"display": "flex", "flexDirection": "column", "gap": "16px"}}>{" "}{(v.nd.initGroups || []).map((g, gI) => (<Fragment key={gI}>{" "}
                    <section style={{"display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                      <h2 className="lb">{g.label}</h2>{" "}{(g.items || []).map((i, iI) => (<Fragment key={iI}>{" "}
                        <div style={{"display": "flex", "flexDirection": "column", "gap": "4px", "padding": "10px 12px", "border": "1px solid #E3E5E9", "borderRadius": "8px"}}>{" "}
                          <div style={{"display": "flex", "alignItems": "baseline", "justifyContent": "space-between", "gap": "8px"}}>
                            <span style={{"fontSize": "13px", "lineHeight": "18px", "fontWeight": "600"}}>{i.name}</span>
                            <a href="#" style={{"flex": "none", "display": "inline-flex", "alignItems": "center", "gap": "4px", "fontSize": "12px"}} onClick={pd()}>{i.link}
                              <svg aria-hidden="true" width="9" height="9" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                                <path d="M4.5 2.5h5v5M9.5 2.5l-7 7"></path></svg></a></div>{" "}
                          <div style={{"fontSize": "12px", "lineHeight": "17px", "color": "#2B3038"}}>{i.aim}</div>{" "}
                          <div style={{"fontSize": "12px", "lineHeight": "16px", "color": "#5B616B"}}>{i.stateLine}{i.hasDone ? (<>
                              <span style={{"color": "#16181D", "fontWeight": "600"}}>{" · Delivered"}</span></>) : null}{i.pend ? (<>
                              <span style={{"color": "#4A5058", "fontWeight": "600"}}>{" · Proposed"}</span></>) : null}</div>{" "}{i.hasRests ? (<>
                            <div style={css(`font-size: 12px; line-height: 16px; color: ${i.wfg}`)}>{i.rests}</div></>) : null}{" "}</div>{" "}</Fragment>))}{" "}</section>{" "}</Fragment>))}{" "}{v.nd.noInits ? (<>
                    <div style={{"fontSize": "13px", "color": "#5B616B"}}>{"No initiatives yet."}</div></>) : null}{" "}</div>{" "}</>) : null}{" "}{v.showDef ? (<>{" "}
                <div style={{"display": "flex", "flexDirection": "column", "gap": "18px"}}>{" "}
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                    <h2 className="lb">{"Business definition"}</h2>{" "}
                    <p style={{"margin": "0", "fontSize": "14px", "lineHeight": "21px"}}>{v.nd.biz}</p>{" "}
                    <div style={{"fontSize": "12px", "lineHeight": "16px", "color": "#5B616B"}}>{"Owner: "}{v.nd.owner}{" · Grain: "}{v.nd.grain}</div>{" "}</section>{" "}
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
                    <h2 className="lb">{"Technical definition"}</h2>{" "}{v.nd.measured ? (<>{" "}
                      <pre className="code">{v.nd.yaml}</pre>{" "}
                      <div style={{"fontSize": "12px", "lineHeight": "17px", "color": "#4A5058"}}>{"From "}
                        <span className="mono" style={{"color": "#16181D"}}>{v.nd.tables}</span>{", through "}
                        <span className="mono" style={{"color": "#16181D"}}>{v.nd.model}</span>{"."}</div>{" "}</>) : null}{" "}{v.nd.notMeasured ? (<>
                      <div style={{"fontSize": "13px", "lineHeight": "18px", "color": "#2B3038"}}>{"No metric yet. Needs "}{v.nd.needs}{"."}</div></>) : null}{" "}</section>{" "}</div>{" "}</>) : null}{" "}{v.showLinkEv ? (<>{" "}
                <div style={{"display": "flex", "flexDirection": "column", "gap": "18px"}}>{" "}
                  <p style={{"margin": "0", "fontSize": "14px", "lineHeight": "21px"}}>{v.lk.stmt}</p>{" "}{v.lk.hasLadder ? (<>{" "}
                    <section style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
                      <div style={{"display": "grid", "gridTemplateColumns": "repeat(4, minmax(0, 1fr))", "gap": "4px"}}>{" "}{(v.lk.ladder || []).map((r, rI) => (<Fragment key={rI}>
                          <div style={{"display": "flex", "flexDirection": "column", "gap": "4px"}}>
                            <span style={css(`display: block; height: 8px; border-radius: 4px; background: ${r.bg}`)}></span>
                            <span style={css(`font-size: 11px; line-height: 14px; font-weight: ${r.fw}; color: ${r.fg}`)}>{r.label}</span></div></Fragment>))}{" "}</div>{" "}</section>{" "}</>) : null}{" "}{v.lk.hasProposal ? (<>{" "}
                    <section style={{"display": "flex", "flexDirection": "column", "gap": "6px", "padding": "12px", "border": "1px dashed #B9BEC6", "borderRadius": "8px"}}>{" "}
                      <h2 className="lb">{"Proposed"}</h2>{" "}
                      <p style={{"margin": "0", "fontSize": "13px", "lineHeight": "19px", "color": "#2B3038"}}>{v.lk.proposal}</p>{" "}
                      <span style={{"fontSize": "12px", "color": "#5B616B"}}>{v.lk.proposalBy}</span>{" "}</section>{" "}</>) : null}{" "}
                  <section style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}
                    <h2 className="lb">{"Research"}</h2>{" "}{(v.lk.research || []).map((x, xI) => (<Fragment key={xI}>{" "}
                      <div style={{"display": "flex", "flexDirection": "column", "gap": "5px", "padding": "10px 12px", "border": "1px solid #E3E5E9", "borderRadius": "8px"}}>{" "}
                        <div style={{"display": "flex", "alignItems": "center", "justifyContent": "space-between", "gap": "8px"}}>
                          <span className="cp" style={css(`color: ${x.c.fg}; background: ${x.c.bg}; border-color: ${x.c.bd}`)}>{x.c.hasDots ? (<>
                              <span className="ds">{(x.c.dots || []).map((dd, ddI) => (<Fragment key={ddI}>
                                  <span className="dt" style={css(`background: ${dd.bg}; border-color: ${dd.bd}`)}></span></Fragment>))}</span></>) : null}{x.c.label}</span>
                          <span className="mono" style={{"fontSize": "12px", "color": "#5B616B"}}>{x.id}</span></div>{" "}
                        <div style={{"fontSize": "13px", "lineHeight": "18px", "fontWeight": "600"}}>{x.finding}</div>{" "}{x.pending ? (<>
                          <div style={{"fontSize": "12px", "lineHeight": "16px", "fontWeight": "600", "color": "#4A5058"}}>{"Proposed"}</div></>) : null}{" "}
                        <details>
                          <summary style={{"cursor": "pointer", "fontSize": "12px", "color": "#4A5058"}}>{"Method"}</summary>
                          <div style={{"marginTop": "4px", "display": "flex", "flexDirection": "column", "gap": "2px", "fontSize": "12px", "lineHeight": "17px", "color": "#2B3038"}}>
                            <span>{x.method}{". "}{x.how}</span>
                            <span>{x.effect}</span>{x.hasCaveat ? (<>
                              <span>{x.caveat}</span></>) : null}
                            <span>{"Sample: "}{x.sample}</span>{x.hasHeld ? (<>
                              <span>{"Held fixed: "}{(x.held || []).map((hf, hfI) => (<Fragment key={hfI}>{hf.isNode ? (<>
                                    <button style={{"padding": "0", "border": "none", "background": "none", "font": "inherit", "color": "#1B48B0", "cursor": "pointer"}} onClick={hf.go}>{hf.label}</button></>) : null}{hf.notNode ? (<>{hf.label}</>) : null}</Fragment>))}</span></>) : null}{x.hasReplaces ? (<>
                              <span>{x.replaces}</span></>) : null}
                            <span style={{"color": "#5B616B"}}>{x.by}</span>
                            <a href="#" style={{"display": "inline-flex", "alignItems": "center", "gap": "5px", "fontSize": "12px"}} onClick={pd()}>{x.link}
                              <svg aria-hidden="true" width="9" height="9" viewBox="0 0 12 12" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                                <path d="M4.5 2.5h5v5M9.5 2.5l-7 7"></path></svg></a></div></details>{" "}</div>{" "}</Fragment>))}{" "}{v.lk.noResearch ? (<>
                      <div style={{"fontSize": "13px", "color": "#5B616B"}}>{"No research yet."}</div></>) : null}{" "}</section>{" "}{v.lk.hasPlanned ? (<>{" "}
                    <section style={{"display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                      <h2 className="lb">{"Planned research"}</h2>{" "}{(v.lk.planned || []).map((pl, plI) => (<Fragment key={plI}>
                        <div style={{"fontSize": "13px", "lineHeight": "18px"}}>
                          <span style={{"fontWeight": "600"}}>{pl.who}</span>{" · "}{pl.what}
                          <span style={{"color": "#5B616B"}}>{" · "}{pl.when}</span></div></Fragment>))}{" "}</section>{" "}</>) : null}{" "}</div>{" "}</>) : null}{" "}{v.showRests ? (<>{" "}
                <div style={{"display": "flex", "flexDirection": "column", "gap": "16px"}}>{" "}{v.lk.hasRT ? (<>{" "}
                    <section style={{"display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                      <h2 className="lb">{"Targets"}</h2>{" "}{(v.lk.rTargets || []).map((x, xI) => (<Fragment key={xI}>
                        <button style={{"display": "flex", "flexDirection": "column", "gap": "3px", "width": "100%", "padding": "9px 12px", "boxSizing": "border-box", "border": "1px solid #E3E5E9", "borderRadius": "8px", "background": "#FFFFFF", "textAlign": "left", "cursor": "pointer", "fontFamily": "inherit", "color": "#16181D"}} onClick={x.go}>
                          <span style={{"fontSize": "13px", "lineHeight": "18px", "fontWeight": "600"}}>{x.label}</span>
                          <span style={{"fontSize": "12px", "lineHeight": "16px", "color": "#2B3038"}}>{x.text}</span>{x.warn ? (<>
                            <span style={{"fontSize": "12px", "lineHeight": "16px", "fontWeight": "600", "color": "#A33608"}}>{x.note}</span></>) : null}</button></Fragment>))}{" "}</section>{" "}</>) : null}{" "}{v.lk.hasRI ? (<>{" "}
                    <section style={{"display": "flex", "flexDirection": "column", "gap": "6px"}}>{" "}
                      <h2 className="lb">{"Initiatives"}</h2>{" "}{(v.lk.rInits || []).map((x, xI) => (<Fragment key={xI}>
                        <div style={{"display": "flex", "flexDirection": "column", "gap": "3px", "padding": "9px 12px", "border": "1px solid #E3E5E9", "borderRadius": "8px"}}>
                          <span style={{"fontSize": "13px", "lineHeight": "18px", "fontWeight": "600"}}>{x.label}</span>
                          <span style={{"fontSize": "12px", "lineHeight": "16px", "color": "#2B3038"}}>{x.text}</span>{x.warn ? (<>
                            <span style={{"fontSize": "12px", "lineHeight": "16px", "fontWeight": "600", "color": "#A33608"}}>{x.note}</span></>) : null}</div></Fragment>))}{" "}</section>{" "}</>) : null}{" "}{v.lk.noRests ? (<>
                    <div style={{"fontSize": "13px", "color": "#5B616B"}}>{"No target or initiative rests on this driver."}</div></>) : null}{" "}</div>{" "}</>) : null}{" "}{v.showQs ? (<>{" "}
                <div style={{"display": "flex", "flexDirection": "column", "gap": "8px"}}>{" "}{(v.qsList || []).map((qq, qqI) => (<Fragment key={qqI}>{" "}
                    <a href="#/agenda" style={{"display": "flex", "gap": "10px", "padding": "10px 12px", "border": "1px solid #E3E5E9", "borderRadius": "8px", "color": "#16181D", "textDecoration": "none"}}>{" "}
                      <span className="mono" style={{"flex": "none", "width": "22px", "fontSize": "12px", "lineHeight": "18px", "fontWeight": "500", "color": "#5B616B"}}>{qq.q}</span>{" "}
                      <span style={{"flex": "1", "minWidth": "0", "display": "flex", "flexDirection": "column", "gap": "5px"}}>{" "}
                        <span style={css(`font-size: 13px; line-height: 18px; font-weight: 600; color: ${qq.tfg}`)}>{qq.text}</span>{" "}
                        <span style={{"display": "flex", "flexWrap": "wrap", "alignItems": "center", "gap": "6px"}}>
                          <span className="cp" style={css(`color: ${qq.sfg}; background: ${qq.sbg}; border-color: ${qq.sbd}`)}>{qq.state}</span>{qq.chain ? (<>
                            <span className="cp" style={{"color": "#16181D", "background": "#FFFFFF", "borderColor": "#16181D"}}>{"Biggest gap"}</span></>) : null}{(qq.flags || []).map((fl, flI) => (<Fragment key={flI}>
                            <span className="cp" style={{"color": "#3D4350", "background": "#F2F3F5", "borderColor": "#E3E5E9"}}>{fl.f}</span></Fragment>))}</span>{" "}{qq.hasAnswer ? (<>
                          <span style={{"fontSize": "12px", "lineHeight": "17px", "color": "#2B3038"}}>{qq.answer}
                            <span style={{"color": "#5B616B"}}>{" · "}{qq.strength}</span></span></>) : null}{" "}
                        <span style={{"fontSize": "12px", "lineHeight": "16px", "color": "#5B616B"}}>{qq.asked}</span>{" "}</span>{" "}</a>{" "}</Fragment>))}{" "}{v.noQs ? (<>
                    <div style={{"fontSize": "13px", "color": "#5B616B"}}>{"No questions yet."}</div></>) : null}{" "}</div>{" "}</>) : null}{" "}{v.showHist ? (<>{" "}
                <div style={{"display": "flex", "flexDirection": "column"}}>{" "}{(v.log || []).map((l, lI) => (<Fragment key={lI}>{" "}
                    <div style={css(`display: grid; grid-template-columns: 84px 1fr; gap: 10px; padding: 8px 0; border-top: 1px solid #ECEEF1; font-size: 12px; line-height: 17px; color: ${l.fc}`)}>{" "}
                      <button style={{"alignSelf": "start", "padding": "0", "border": "none", "background": "none", "font": "inherit", "color": "inherit", "cursor": "pointer", "textAlign": "left", "whiteSpace": "nowrap"}} onClick={l.jump}>{l.date}</button>{" "}
                      <span style={{"display": "flex", "flexDirection": "column", "gap": "2px"}}>
                        <span>
                          <span style={{"fontWeight": "600"}}>{l.type}</span>{" · "}{l.text}</span>
                        <span style={{"color": "#5B616B"}}>{l.who}</span></span>{" "}</div>{" "}</Fragment>))}{" "}</div>{" "}</>) : null}{" "}</>) : null}{" "}</div>{" "}</section>{" "}</>) : null}{" "}</div>
  );
}
