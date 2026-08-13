from datetime import datetime

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, dash_table, dcc, html
from flask import jsonify

from src.analytics import (apply_scope, cohort_codes, indicator_change, level_transitions,
                           maturity_distribution, ordered_periods, score_trend)
from src.config import MAX_POINTS, PROCESSED_DIR


def read(name): return pd.read_csv(PROCESSED_DIR / name, dtype={"renipress": "string"})


wide, long, master = read("hearts_wide.csv"), read("hearts_long.csv"), read("maestro_renipress.csv")
quality, audit = read("reporte_calidad.csv"), read("auditoria_archivos.csv")
conditions = sorted(wide.condicion.dropna().unique()); periods = ordered_periods(wide)
jurisdictions = sorted(wide.jurisdiccion.dropna().unique())
updated_at = datetime.fromtimestamp((PROCESSED_DIR / "hearts_wide.csv").stat().st_mtime).strftime("%d/%m/%Y %H:%M")
CONDITION_PALETTES = {
    "HTA": ["#DCE8F5", "#AFCBE5", "#72A8D2", "#2879AE", "#004A75"],
    "DM2": ["#FCE4EC", "#F8BBD0", "#F48FB1", "#EC407A", "#AD1457"],
    "ERC": ["#E8F5E9", "#C8E6C9", "#81C784", "#43A047", "#1B5E20"],
}
TOTAL_JURISDICTIONS = 29


def palette(condition): return CONDITION_PALETTES.get(condition, CONDITION_PALETTES["HTA"])
def level_color_map(condition): return {str(i): color for i, color in enumerate(palette(condition), 1)}
def accent(condition): return palette(condition)[3]
app = Dash(__name__, title="HEARTS | Índice de madurez", suppress_callback_exceptions=True); server = app.server


@server.get("/health")
def health(): return jsonify(status="ok", rows=len(wide), periods=periods, quality_issues=len(quality))


def card(title, value, note=""): return html.Div([html.Span(title), html.Strong(value), html.Small(note)], className="kpi-card")


def empty(message="No hay datos para esta selección", height=390):
    fig = go.Figure(); fig.add_annotation(text=message, x=.5, y=.5, showarrow=False, font={"size": 16, "color": "#617484"})
    fig.update_layout(template="plotly_white", height=height, xaxis={"visible": False}, yaxis={"visible": False}); return fig


def graph_card(fig, note=None):
    children = [dcc.Graph(figure=fig, config={"displaylogo": False})]
    if note: children.append(html.P(note, className="figure-note"))
    return html.Div(children, className="graph-card")


def data_table(df, page=12):
    return dash_table.DataTable(data=df.to_dict("records"), columns=[{"name": c.replace("_", " ").title(), "id": c} for c in df],
        page_size=page, sort_action="native", filter_action="native", export_format="xlsx",
        style_table={"overflowX": "auto"}, style_cell={"fontFamily": "Arial", "fontSize": 12, "padding": 8, "whiteSpace": "normal", "height": "auto"},
        style_header={"fontWeight": "bold", "backgroundColor": "#EAF4F7", "color": "#003B5C"})


def scoped(condition, selected=None, facility=None): return apply_scope(wide, condition, selected, facility)
def current(condition, period, selected=None, facility=None): return scoped(condition, selected, facility).query("periodo == @period").copy()


def profile(d):
    if d.empty: return None
    r=d.iloc[0]
    return html.Div([html.Div([html.H3(r.eess),html.P(f"RENIPRESS {r.renipress} · {r.categoria} · {r.jurisdiccion}")]),
        html.Div([html.Strong(f"{r.puntaje:.0f}/{MAX_POINTS[r.condicion]}"),html.Small("Puntaje")]),
        html.Div([html.Strong(str(r.nivel_nombre)),html.Small("Nivel de madurez")]),html.Div([html.Strong(str(r.red)),html.Small("Red")])],className="facility-profile")


def level_fig(data,title,condition):
    if data.empty: return empty()
    fig=px.bar(data,x="periodo",y="porcentaje",color=data.nivel.astype(str),text="porcentaje",barmode="stack",color_discrete_map=level_color_map(condition),hover_data=["eess","nivel_nombre"])
    fig.update_traces(texttemplate="%{text:.1f}%",textposition="inside"); fig.update_layout(title=title,template="plotly_white",height=450,xaxis_title="Periodo",yaxis_title="% de EESS",legend_title="Nivel",yaxis={"range":[0,100]}); return fig


def change_fig(data,title,condition):
    if data.empty: return empty("Seleccione al menos dos periodos")
    d=data.sort_values("cambio_pp").copy(); d["dirección"]=np.where(d.cambio_pp.gt(0),"Mejora",np.where(d.cambio_pp.lt(0),"Retroceso","Sin cambio"))
    colors=palette(condition)
    fig=px.bar(d,x="cambio_pp",y="intervencion",orientation="h",text="cambio_pp",color="dirección",color_discrete_map={"Mejora":colors[4],"Retroceso":colors[1],"Sin cambio":"#83929A"},hover_data=["cumplimiento_inicial","cumplimiento_final","eess_inicial","eess_final"])
    fig.update_traces(texttemplate="%{text:+.1f} pp",textposition="outside"); limit=max(10,float(d.cambio_pp.abs().max())*1.25)
    fig.update_layout(title=title,template="plotly_white",height=max(610,len(d)*38),xaxis={"range":[-limit,limit],"title":"Cambio en puntos porcentuales"},yaxis_title="",legend_title=""); fig.add_vline(x=0,line_color="#617484"); return fig


app.layout=html.Div([dcc.Download(id="download-filtered"),dcc.Download(id="download-transitions"),
 html.Header([html.Img(src=app.get_asset_url("logo_denot.png"),className="denot-logo",alt="Ministerio de Salud - DENOT"),html.Div([html.H1("ESTRATEGIA PARA EL ABORDAJE DE LAS ENFERMEDADES NO TRANSMISIBLES PRIORIZADAS EN EL PRIMER NIVEL DE ATENCIÓN: ÍNDICE DE MADUREZ INICIATIVA HEARTS"),html.Small(f"Actualizado {updated_at}")],className="institutional-title")],className="hero institutional-hero"),
 html.Main([html.Aside([html.H3("Filtros"),html.Label("Módulo"),dcc.RadioItems(id="condition",options=[{"label":c,"value":c} for c in conditions],value=conditions[0],className="segmented"),
  html.Label("Periodo actual"),dcc.Dropdown(id="period",options=periods,value=periods[-1],clearable=False),html.Label("Periodos de comparación"),dcc.Dropdown(id="compare-periods",options=periods,value=periods,multi=True,clearable=False),
  html.Label("Jurisdicción"),dcc.Dropdown(id="jurisdiction",options=jurisdictions,value=[],multi=True,placeholder="Todas"),html.Label("Establecimiento"),dcc.Dropdown(id="facility",placeholder="Buscar nombre o RENIPRESS",className="facility-dropdown",optionHeight=38),
  html.Button("Restablecer filtros",id="reset",className="secondary-button"),html.Hr(),html.H4("Descargas"),html.Button("Base filtrada",id="btn-filtered",className="download-button"),html.Button("Transiciones de nivel",id="btn-transitions",className="download-button"),
  html.Hr(),html.H4("Fuente oficial"),html.P("La identificación, categoría, jurisdicción y georreferenciación proceden del maestro RENIPRESS HEARTS.")],className="filters"),
 html.Section([html.Div(id="scope-note",className="scope-note"),html.Div(id="kpis",className="kpi-grid"),dcc.Tabs(id="view",value="summary",children=[dcc.Tab(label="Resumen",value="summary"),dcc.Tab(label="Mapa",value="map"),dcc.Tab(label="Jurisdicciones",value="jurisdictions"),dcc.Tab(label="Comparación temporal",value="timeline"),dcc.Tab(label="Indicadores",value="indicators"),dcc.Tab(label="Calidad de reporte",value="quality")]),html.Div(id="content",className="content")],className="workspace")],className="shell"),
 html.Footer("Modelo Integrado de Control de Enfermedades No Transmisibles basado en HEARTS · Validación funcional: DENOT")],className="page")


@app.callback(Output("period","value"),Output("compare-periods","value"),Output("jurisdiction","value"),Output("facility","value"),Input("reset","n_clicks"),prevent_initial_call=True)
def reset_filters(_): return periods[-1],periods,[],None


@app.callback(Output("facility","options"),Input("condition","value"),Input("jurisdiction","value"))
def facility_options(condition,selected):
    d=scoped(condition,selected)[["renipress","eess","jurisdiccion"]].drop_duplicates().sort_values(["eess","jurisdiccion"]); compact=selected and len(selected)==1
    return [{"label":f"{r.eess} | {r.renipress}" if compact else f"{r.eess} | {r.jurisdiccion} | {r.renipress}","value":r.renipress,"title":f"{r.eess} · {r.jurisdiccion} · {r.renipress}"} for r in d.itertuples()]


@app.callback(Output("kpis","children"),Output("scope-note","children"),Output("content","children"),Input("condition","value"),Input("period","value"),Input("compare-periods","value"),Input("jurisdiction","value"),Input("facility","value"),Input("view","value"))
def render(condition,period,comparison,selected,facility,view):
    comparison=ordered_periods(wide,comparison or []); d=current(condition,period,selected,facility)
    avg=d.puntaje.mean(); high=100*d.nivel.isin([3,4,5]).mean() if len(d) else np.nan
    n_jur=d.jurisdiccion.nunique()
    cards=[card("EESS que reportaron",f"{d.renipress.nunique():,}","en el semestre seleccionado"),card("Jurisdicciones que reportaron",f"{n_jur} de {TOTAL_JURISDICTIONS}","DIRIS, DIRESA y GERESA"),card("Puntaje promedio",f"{avg:.1f}" if pd.notna(avg) else "—",f"máximo {MAX_POINTS[condition]}"),card("Nivel 3 a 5",f"{high:.1f}%" if pd.notna(high) else "—","madurez parcial o mayor")]
    scope=f"{condition} · {period} · "+(f"{len(selected)} jurisdicción(es)" if selected else "ámbito nacional")+f" · Comparación: {', '.join(comparison) if comparison else 'sin periodos'}"
    if d.empty and view not in ["timeline","quality"]: return cards,scope,graph_card(empty())
    if view=="summary":
        levels=d.groupby(["nivel","nivel_nombre"],as_index=False).agg(eess=("renipress","nunique")); levels["porcentaje"]=100*levels.eess/levels.eess.sum()
        fig=px.bar(levels,x="nivel_nombre",y="porcentaje",color=levels.nivel.astype(str),text="porcentaje",color_discrete_map=level_color_map(condition)); fig.update_traces(texttemplate="%{text:.1f}%",textposition="outside"); fig.update_layout(title="Distribución actual de niveles de madurez",template="plotly_white",showlegend=False,height=430,xaxis_title="",yaxis_title="% de EESS")
        table=d[["renipress","eess","jurisdiccion","categoria","puntaje","nivel_nombre"]].sort_values(["jurisdiccion","eess"]); parts=[profile(d) if facility else None,graph_card(fig),html.H3("Detalle del corte"),data_table(table)]
        return cards,scope,html.Div([x for x in parts if x is not None])
    if view=="map":
        geo=d.dropna(subset=["latitud","longitud"]); fig=px.scatter_mapbox(geo,lat="latitud",lon="longitud",color="nivel",hover_name="eess",hover_data={"renipress":True,"jurisdiccion":True,"puntaje":True,"latitud":False,"longitud":False},zoom=4.2,center={"lat":-9.2,"lon":-75},color_continuous_scale=palette(condition),range_color=[1,5]); fig.update_layout(mapbox_style="carto-positron",margin={"l":0,"r":0,"t":50,"b":0},title="Establecimientos HEARTS georreferenciados",height=620); return cards,scope,graph_card(fig)
    if view=="jurisdictions":
        if selected and len(selected)==1:
            detail=d.sort_values("puntaje"); fig=px.bar(detail,y="eess",x="puntaje",orientation="h",text="puntaje",color="nivel",color_continuous_scale=palette(condition),range_color=[1,5],hover_data=["renipress","categoria","nivel_nombre"]); fig.update_traces(texttemplate="%{text:.0f}",textposition="outside"); fig.update_layout(title=f"Puntaje por EESS — {selected[0]}",template="plotly_white",height=max(560,len(detail)*27),yaxis_title="",xaxis_title="Puntaje",coloraxis_colorbar_title="Nivel"); return cards,scope,html.Div([graph_card(fig),data_table(detail[["renipress","eess","categoria","puntaje","nivel_nombre"]])])
        summary=d.groupby("jurisdiccion",as_index=False).agg(eess=("renipress","nunique"),puntaje_promedio=("puntaje","mean"),nivel_3_5=("nivel",lambda s:100*s.isin([3,4,5]).mean())).sort_values("puntaje_promedio")
        fig=px.bar(summary,y="jurisdiccion",x="puntaje_promedio",orientation="h",text="puntaje_promedio",hover_data=["eess","nivel_3_5"],color="puntaje_promedio",color_continuous_scale=palette(condition)); fig.update_traces(texttemplate="%{text:.1f}",textposition="outside"); fig.update_layout(title="Puntaje promedio por jurisdicción",template="plotly_white",height=max(560,len(summary)*31),coloraxis_showscale=False,yaxis_title="",xaxis_title="Puntaje promedio")
        return cards,scope,html.Div([graph_card(fig),data_table(summary.round(2))])
    if view=="timeline":
        if not comparison: return cards,scope,graph_card(empty("Seleccione periodos de comparación"))
        transverse=score_trend(wide,comparison,condition,selected,facility,False); cohort=score_trend(wide,comparison,condition,selected,facility,True); cohort_n=len(cohort_codes(scoped(condition,selected,facility),comparison))
        colors=palette(condition)
        fig_t=px.line(transverse,x="periodo",y="puntaje_promedio",markers=True,text="puntaje_promedio",hover_data=["eess"]); fig_t.update_traces(texttemplate="%{text:.1f}",textposition="top center",line={"width":4,"color":colors[3]},marker={"size":10}); fig_t.update_layout(title="Puntaje promedio — modo transversal",template="plotly_white",height=420,yaxis_title="Puntaje promedio",xaxis_title="Periodo")
        fig_c=px.line(cohort,x="periodo",y="puntaje_promedio",markers=True,text="puntaje_promedio",hover_data=["eess"]); fig_c.update_traces(texttemplate="%{text:.1f}",textposition="top center",line={"width":4,"color":colors[4]},marker={"size":10}); fig_c.update_layout(title="Puntaje promedio — cohorte comparable",template="plotly_white",height=420,yaxis_title="Puntaje promedio",xaxis_title="Periodo")
        dist_t=maturity_distribution(wide,comparison,condition,selected,facility,False); dist_c=maturity_distribution(wide,comparison,condition,selected,facility,True); detail,trans=level_transitions(wide,comparison,condition,selected,facility)
        if trans.empty: fig_trans=empty("Seleccione al menos dos periodos")
        else:
            fig_trans=px.bar(trans,x="resultado",y="porcentaje",color="resultado",text="porcentaje",color_discrete_map={"Subió":colors[4],"Se mantuvo":colors[2],"Bajó":colors[0]},hover_data=["eess"]); fig_trans.update_traces(texttemplate="%{text:.1f}%",textposition="outside"); fig_trans.update_layout(title="Cambio de nivel: primer vs. último periodo",template="plotly_white",height=420,yaxis_title="% de EESS",xaxis_title="",showlegend=False)
        return cards,scope,html.Div([html.Div([html.Strong(f"Cohorte comparable: {cohort_n:,} EESS"),html.Span(" presentes en todos los periodos seleccionados")],className="cohort-note"),html.Div([graph_card(fig_t),graph_card(fig_c)],className="two-column"),graph_card(level_fig(dist_t,"Niveles de madurez — modo transversal",condition)),graph_card(level_fig(dist_c,"Niveles de madurez — cohorte comparable",condition)),graph_card(fig_trans),html.H3("Detalle de transiciones"),data_table(detail.round(2)) if not detail.empty else html.P("No disponible")])
    if view=="indicators":
        ld=apply_scope(long,condition,selected,facility); actual=ld[ld.periodo.eq(period)]; ind=actual.groupby(["n_intervencion","intervencion"],as_index=False).agg(cumplimiento=("cumple_pct","mean"),valor_observado=("valor_pct","mean"),eess=("renipress","nunique")).sort_values("n_intervencion")
        def current_fig(metric,title):
            fig=px.bar(ind,x=metric,y="intervencion",orientation="h",text=metric,color=metric,color_continuous_scale=palette(condition),hover_data=["eess"]); fig.update_traces(texttemplate="%{text:.1f}%",textposition="outside"); fig.update_layout(title=title,template="plotly_white",height=max(610,len(ind)*38),xaxis={"range":[0,105],"title":"Porcentaje"},yaxis_title="",coloraxis_showscale=False); fig.update_yaxes(autorange="reversed"); return fig
        change_t=indicator_change(long,comparison,condition,selected,facility,False); change_c=indicator_change(long,comparison,condition,selected,facility,True); cohort_pair=int(change_c.eess_inicial.min()) if not change_c.empty else 0
        compare_note=f"Comparación {comparison[0]} → {comparison[-1]} · cohorte común: {cohort_pair:,} EESS" if len(comparison)>=2 else "Seleccione al menos dos periodos"
        return cards,scope,html.Div([graph_card(current_fig("cumplimiento","EESS que cumplen la meta por indicador")),graph_card(current_fig("valor_observado","Valor promedio observado por indicador")),html.Div(compare_note,className="cohort-note"),graph_card(change_fig(change_t,"Cambio del cumplimiento — modo transversal",condition)),graph_card(change_fig(change_c,"Cambio del cumplimiento — cohorte comparable",condition))])
    report_table=(d.groupby("jurisdiccion",as_index=False).agg(centros_que_reportaron=("renipress","nunique")).sort_values("jurisdiccion").rename(columns={"jurisdiccion":"jurisdicción"}))
    return cards,scope,html.Div([html.H2("Centros que reportaron por jurisdicción"),html.P(f"{condition} · {period}. Se muestra el número de RENIPRESS únicos con información en el semestre seleccionado."),data_table(report_table,page=29)])


@app.callback(Output("download-filtered","data"),Input("btn-filtered","n_clicks"),State("condition","value"),State("period","value"),State("jurisdiction","value"),State("facility","value"),prevent_initial_call=True)
def download_filtered(_,condition,period,selected,facility): return dcc.send_data_frame(current(condition,period,selected,facility).to_excel,f"HEARTS_{condition}_{period}_filtrado.xlsx",index=False)


@app.callback(Output("download-transitions","data"),Input("btn-transitions","n_clicks"),State("condition","value"),State("compare-periods","value"),State("jurisdiction","value"),State("facility","value"),prevent_initial_call=True)
def download_transitions(_,condition,comparison,selected,facility):
    detail,_=level_transitions(wide,comparison or [],condition,selected,facility); return dcc.send_data_frame(detail.to_excel,f"Transiciones_nivel_{condition}.xlsx",index=False)


if __name__=="__main__": app.run_server(host="0.0.0.0",port=8050,debug=False)
