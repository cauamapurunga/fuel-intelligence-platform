import os
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import psycopg
import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / '.env')
st.set_page_config(page_title='Fuel Intelligence Platform', layout='wide')

FREQUENCIES = {'Dia': 'D', 'Semana': 'W-SUN', 'Mês': 'M'}
COLORS = {"GASOLINA": "#F5B942", "GASOLINA ADITIVADA": "#EF4444", "ETANOL": "#38BDF8"}
OTHER_COLORS = ['#9333EA', '#BE185D', '#0E7490', '#64748B']
UF_NAMES = dict(zip(
    'AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split(),
    ['Acre', 'Alagoas', 'Amapá', 'Amazonas', 'Bahia', 'Ceará', 'Distrito Federal',
     'Espírito Santo', 'Goiás', 'Maranhão', 'Mato Grosso', 'Mato Grosso do Sul',
     'Minas Gerais', 'Pará', 'Paraíba', 'Paraná', 'Pernambuco', 'Piauí',
     'Rio de Janeiro', 'Rio Grande do Norte', 'Rio Grande do Sul', 'Rondônia',
     'Roraima', 'Santa Catarina', 'São Paulo', 'Sergipe', 'Tocantins'],
))

CATALOG_SQL = '''
SELECT d.fuel_type, f.unit, MIN(t.date_day) AS first_date,
       MAX(t.date_day) AS last_date
FROM analytics.fact_fuel_prices f
JOIN analytics.dim_fuel d ON d.fuel_id = f.fuel_id
JOIN analytics.dim_date t ON t.date_id = f.date_id
WHERE f.unit IS NOT NULL
GROUP BY d.fuel_type, f.unit
ORDER BY d.fuel_type, f.unit
'''

st.html('''
<style>
[data-testid="stMainBlockContainer"] {
    max-width: 1500px;
    padding-top: 3rem !important;
    padding-bottom: 1rem !important;
}
[data-testid="stSidebarUserContent"] {
    padding-top: 0.25rem !important;
    padding-bottom: 0.75rem !important;
}
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] {
    gap: 0.55rem;
}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
    gap: 0.5rem;
}
h1, h2, h3 {letter-spacing: -0.025em;}
h1 {font-size: 1.9rem !important; padding: 0.15rem 0 !important;}
h2 {font-size: 1.25rem !important; margin: 0 !important; padding: 0.2rem 0 !important;}
h3 {font-size: 1.1rem !important; padding: 0.2rem 0 !important;}
[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums; font-size: 1.75rem;}
[data-testid="stMetricLabel"] {font-size: .9rem;}
</style>
''')


@st.cache_data(ttl=300, max_entries=48, show_spinner=False)
def query(sql, params=()):
    with psycopg.connect(
        host=os.environ['POSTGRES_HOST'], port=os.environ['POSTGRES_PORT'],
        dbname=os.environ['POSTGRES_DB'], user=os.environ['POSTGRES_USER'],
        password=os.environ['POSTGRES_PASSWORD'], connect_timeout=8,
        options='-c default_transaction_read_only=on -c statement_timeout=90000',
    ) as conn:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])


def number(value):
    return f'{value:,}'.replace(',', '.')


def fuel_label(value):
    return value.title()


def period_label(value, frequency):
    if frequency == 'M':
        return value.strftime('%m/%Y')
    return value.strftime('%d/%m/%Y')


def trend_figure(temporal, fuels, frequency, start, end, show_values=False):
    # Preserve real gaps: no interpolation through missing collection intervals.
    periods = pd.period_range(start, end, freq=frequency).to_timestamp()
    fig = go.Figure()
    for i, fuel in enumerate(fuels):
        values = temporal[temporal.fuel_type == fuel].set_index('period').reindex(periods)
        if values.average.notna().sum() == 0:
            continue
        color = COLORS.get(fuel, OTHER_COLORS[i % len(OTHER_COLORS)])
        # Limit visible labels, not the underlying observations.
        valid_positions = [i for i, v in enumerate(values.average) if pd.notna(v)]
        max_labels = 12
        if len(valid_positions) > max_labels:
            label_positions = {
                valid_positions[round(i * (len(valid_positions) - 1) / (max_labels - 1))]
                for i in range(max_labels)
            }
        else:
            label_positions = set(valid_positions)
        labels = [
            f'R$ {v:.2f}'.replace('.', ',') if i in label_positions else ''
            for i, v in enumerate(values.average)
        ]
        fig.add_trace(go.Scatter(
            x=periods, y=values.average, name=fuel_label(fuel),
            mode='lines+markers+text' if show_values else 'lines+markers', connectgaps=False,
            text=labels if show_values else None,
            textposition='bottom center' if fuel == 'GASOLINA' else 'top center',
            textfont=dict(size=10, color=color), cliponaxis=False,
            line=dict(color=color, width=2.6), marker=dict(size=5, color=color),
            customdata=values[['observations']].to_numpy(),
            hovertemplate='R$ %{y:.2f}<br>%{customdata[0]:,.0f} registros de preços<extra>%{fullData.name}</extra>',
        ))
    fig.update_layout(
        height=320, margin=dict(l=65, r=30, t=34, b=40),
        hovermode='x unified', separators=',.',
        legend=dict(orientation='h', x=0, y=1.04, xanchor='left', yanchor='bottom', title=None),
    )
    fig.update_xaxes(title=None, tickformat='%m/%Y' if frequency == 'M' else '%d/%m',
                     hoverformat='%d/%m/%Y', automargin=True, showgrid=False)
    fig.update_yaxes(title='Preço médio', tickprefix='R$ ', tickformat='.2f',
                     automargin=True, zeroline=False)
    return fig


def columns_config():
    return {
        'fuel_type': 'Combustível', 'state': 'UF', 'city': 'Município',
        'neighborhood': 'Bairro',
        'average': st.column_config.NumberColumn('Média no período (R$)', format='%.2f'),
        'latest': st.column_config.NumberColumn('Último intervalo (R$)', format='%.2f'),
        'change_pct': st.column_config.NumberColumn('Variação (%)', format='%+.2f%%'),
        'observations': st.column_config.NumberColumn('Registros de preços', format='%d'),
        'latest_n': st.column_config.NumberColumn('Registros no último intervalo', format='%d'),
        'stations': st.column_config.NumberColumn('Postos', format='%d'),
    }


def reset_station():
    st.session_state['station_filter'] = None


def reset_neighborhood():
    st.session_state['neighborhood_filter'] = None
    reset_station()


def reset_city():
    st.session_state['city_filter'] = 'Todos'
    reset_neighborhood()


# Only aggregate or bounded queries reach Python. All values from widgets are bound.
FROM_SQL = '''
FROM analytics.fact_fuel_prices f
JOIN analytics.dim_location l ON l.location_id = f.location_id
JOIN analytics.dim_station s ON s.station_id = f.station_id
JOIN analytics.dim_date t ON t.date_id = f.date_id
JOIN analytics.dim_fuel d ON d.fuel_id = f.fuel_id
'''
NEIGHBORHOOD = "COALESCE(NULLIF(BTRIM(s.neighborhood), ''), 'Não informado')"
FIELDS = {'state': 'l.state', 'city': 'l.city', 'neighborhood': NEIGHBORHOOD,
          'station_id': 'f.station_id'}
DATE_TRUNC = {'D': 'day', 'W-SUN': 'week', 'M': 'month'}
DETAIL_LIMIT = 500
EXPORT_LIMIT = 10000


def scoped_sql(unit, fuels, start, end, state=None, city=None, neighborhood=None,
               station=None, search=None):
    conditions = ['f.unit = %s', 'd.fuel_type = ANY(%s)', 'f.date_id BETWEEN %s AND %s']
    params = [unit, list(fuels), int(start.strftime('%Y%m%d')), int(end.strftime('%Y%m%d'))]
    for field, value in [('state', state), ('city', city), ('neighborhood', neighborhood),
                         ('station_id', station)]:
        if value is not None:
            conditions.append(f'{FIELDS[field]} = %s')
            params.append(value)
    if search:
        conditions.append("(STRPOS(LOWER(COALESCE(s.station_name, '')), LOWER(%s)) > 0 OR STRPOS(s.cnpj, %s) > 0)")
        params.extend([search, search])
    return FROM_SQL + ' WHERE ' + ' AND '.join(conditions), tuple(params)


def query_scope(columns, scope, tail=''):
    sql, params = scoped_sql(**scope)
    return query('SELECT ' + columns + sql + tail, params)


def comparison_sql(scope, field, frequency):
    # Whitelisted expressions only. The bounds are common to all groups.
    group = 'd.fuel_type' if field == 'fuel_type' else FIELDS[field]
    bucket = DATE_TRUNC[frequency]
    source, params = scoped_sql(**scope)
    station_fields = ', s.station_name, s.cnpj' if field == 'station_id' else ''
    station_totals = ', MAX(station_name) AS station_name, MAX(cnpj) AS cnpj' if field == 'station_id' else ''
    station_output = ', g.station_name, g.cnpj' if field == 'station_id' else ''
    sql = f'''
    WITH filtered AS (
        SELECT {group} AS group_key, DATE_TRUNC('{bucket}', t.date_day)::date AS period,
               f.sale_price AS price, f.station_id{station_fields}
        {source}
    ), periods AS (
        SELECT group_key, period, AVG(price) AS average, COUNT(*) AS observations
        FROM filtered GROUP BY group_key, period
    ), bounds AS (
        SELECT MIN(period) AS first_period, MAX(period) AS last_period FROM periods
    ), totals AS (
        SELECT group_key, AVG(price) AS average, COUNT(*) AS observations,
               COUNT(DISTINCT station_id) AS stations{station_totals}
        FROM filtered GROUP BY group_key
    )
    SELECT g.group_key AS {field}, g.average::double precision AS average,
           g.observations, g.stations, e.average::double precision AS latest,
           e.observations AS latest_n, b.first_period, b.last_period,
           CASE WHEN b.first_period <> b.last_period
                THEN ((e.average / NULLIF(i.average, 0) - 1) * 100)::double precision
           END AS change_pct{station_output}
    FROM totals g CROSS JOIN bounds b
    LEFT JOIN periods i ON i.group_key = g.group_key AND i.period = b.first_period
    LEFT JOIN periods e ON e.group_key = g.group_key AND e.period = b.last_period
    ORDER BY g.average, g.group_key
    '''
    return query(sql, params)


def choice(key, options, fallback):
    if st.session_state.get(key) not in options:
        st.session_state[key] = fallback


def station_label(row):
    name = row.station_name if pd.notna(row.station_name) and row.station_name else 'Posto sem nome'
    return f'{name} — {row.cnpj}'


def date_span(frame, frequency):
    first = pd.Timestamp(frame.first_period.iloc[0])
    last = pd.Timestamp(frame.last_period.iloc[0])
    return f'{period_label(first, frequency)} a {period_label(last, frequency)}'


with st.sidebar:
    st.header('Fuel Intelligence')
    st.caption('Explorador de preços · ANP')
    if st.button('Atualizar dados', width='stretch'):
        query.clear()

try:
    catalog = query(CATALOG_SQL)
except (psycopg.Error, KeyError):
    st.error('Não foi possível consultar o banco. Verifique o Docker, o .env e o Data Warehouse.')
    st.stop()
if catalog.empty:
    st.info('O Data Warehouse ainda não possui registros. Execute o ETL e o dbt build.')
    st.stop()

with st.sidebar:
    st.subheader('Filtros')
    units = catalog.groupby('unit').fuel_type.nunique().sort_values(ascending=False).index.tolist()
    unit = st.selectbox('Unidade', units) if len(units) > 1 else units[0]
    available = catalog[catalog.unit == unit]
    fuels = sorted(available.fuel_type.unique().tolist(), key=lambda f: (
        list(COLORS).index(f) if f in COLORS else len(COLORS), f))
    selected = st.multiselect('Combustíveis', fuels, default=fuels,
                              format_func=fuel_label, key=f'fuels_{unit}')
    if not selected:
        st.info('Selecione pelo menos um combustível.')
        st.stop()
    first_date, last_date = available.first_date.min(), available.last_date.max()
    period = st.date_input('Período de coleta', value=(first_date, last_date),
                           min_value=first_date, max_value=last_date, format='DD/MM/YYYY',
                           key=f'dates_{unit}_{first_date}_{last_date}')
    if not isinstance(period, (tuple, list)) or len(period) != 2:
        st.info('Selecione o início e o fim do período.')
        st.stop()
    start, end = period

base = dict(unit=unit, fuels=selected, start=start, end=end)

try:
    with st.sidebar:
        geography = query_scope('DISTINCT l.state, l.city', base, ' ORDER BY l.state, l.city')
        if geography.empty:
            st.info('Não há registros no período selecionado.')
            st.stop()
        states = ['Todas'] + sorted(geography.state.dropna().unique().tolist())
        if st.session_state.get('state_filter') not in states:
            st.session_state['state_filter'] = 'Todas'
            reset_city()
        state = st.selectbox('UF', states, key='state_filter', on_change=reset_city,
                             format_func=lambda x: x if x == 'Todas' else f'{x} — {UF_NAMES.get(x, x)}')
        state_scope = dict(base, state=None if state == 'Todas' else state)
        cities = ['Todos'] + (sorted(geography.loc[geography.state == state, 'city'].dropna().unique().tolist())
                             if state != 'Todas' else [])
        if st.session_state.get('city_filter') not in cities:
            reset_city()
        city = st.selectbox('Município', cities, key='city_filter', disabled=state == 'Todas',
                            on_change=reset_neighborhood)
        city_scope = dict(state_scope, city=None if city == 'Todos' else city)
        neighborhoods = [None]
        if city != 'Todos':
            available_neighborhoods = query_scope(f'DISTINCT {NEIGHBORHOOD} AS neighborhood', city_scope,
                                                  ' ORDER BY neighborhood')
            neighborhoods += available_neighborhoods.neighborhood.tolist()
        if st.session_state.get('neighborhood_filter') not in neighborhoods:
            reset_neighborhood()
        neighborhood = st.selectbox('Bairro', neighborhoods, key='neighborhood_filter',
                                    disabled=city == 'Todos', on_change=reset_station,
                                    format_func=lambda v: 'Todos' if v is None else v)
        neighborhood_scope = dict(city_scope, neighborhood=neighborhood)
        station_labels = {}
        if city != 'Todos':
            stations = query_scope('DISTINCT f.station_id, s.station_name, s.cnpj', neighborhood_scope,
                                   ' ORDER BY s.station_name, s.cnpj, f.station_id')
            station_labels = {r.station_id: station_label(r) for r in stations.itertuples(index=False)}
        station_options = [None] + list(station_labels)
        choice('station_filter', station_options, None)
        station = st.selectbox('Posto', station_options, key='station_filter', disabled=city == 'Todos',
                               format_func=lambda v: 'Todos' if v is None else station_labels[v])
        if city != 'Todos':
            st.caption(f'{number(len(station_labels))} postos no recorte. Bairro e nome: cadastro mais recente da base.')
        st.caption(f'Unidade: {unit}')
        st.caption('Pesquisa amostral da ANP. Preços históricos, não em tempo real.')

    local = dict(neighborhood_scope, station=station)
    place = 'Brasil' if state == 'Todas' else UF_NAMES.get(state, state)
    if city != 'Todos':
        place = f'{city.title()} / {state}'
    if neighborhood is not None:
        place += f' · {neighborhood.title()}'
    if station is not None:
        place += f' · {station_labels[station]}'
    st.title('Fuel Intelligence Platform')
    st.caption(f'{place} · {start:%d/%m/%Y} a {end:%d/%m/%Y} · Preços em {unit}')
    with st.spinner('Calculando indicadores no PostgreSQL...'):
        metrics_row = query_scope('''COUNT(*) AS records, COUNT(DISTINCT f.station_id) AS stations,
            COUNT(DISTINCT l.location_id) AS cities, COUNT(DISTINCT l.state) AS states''', local).iloc[0]
    if not metrics_row.records:
        st.info('Nenhum registro para essa localidade. Altere os filtros.')
        st.stop()
    metrics = st.columns(4)
    for col, label, value in zip(metrics, ['Registros de preços', 'Postos pesquisados', 'Municípios', 'UFs'],
                                 [metrics_row.records, metrics_row.stations, metrics_row.cities, metrics_row.states]):
        col.metric(label, number(int(value)))

    heading_col, frequency_col, labels_col = st.columns([2.1, 2, 1.8], vertical_alignment='center')
    with heading_col:
        st.header('Evolução dos preços')
    with frequency_col:
        frequency_label = st.radio(
            'Agrupar por', list(FREQUENCIES),
            index=2 if (end-start).days > 180 else 1,
            horizontal=True, label_visibility='collapsed'
        )
    frequency = FREQUENCIES[frequency_label]
    period_count = len(pd.period_range(start, end, freq=frequency))
    with labels_col:
        show_values = st.checkbox(
            'Mostrar valores no gráfico',
            value=period_count <= 18,
            key=f'labels_{frequency}_{start}_{end}',
            help='Exibe até 12 valores por combustível. Todos os pontos continuam disponíveis ao passar o mouse.'
        )
    bucket = DATE_TRUNC[frequency]
    temporal = query_scope(f'''d.fuel_type, DATE_TRUNC('{bucket}', t.date_day)::date AS period,
        AVG(f.sale_price)::double precision AS average, COUNT(*) AS observations''', local,
        ' GROUP BY 1, 2 ORDER BY 2, 1')
    temporal['period'] = pd.to_datetime(temporal.period)
    first, last = temporal.period.min(), temporal.period.max()
    if first == last:
        st.info('Há apenas um intervalo de coleta. Amplie o período ou escolha uma granularidade menor.')
    st.plotly_chart(trend_figure(temporal, selected, frequency, start, end, show_values),
                    width='stretch', key='price_trend', config={'displaylogo': False, 'scrollZoom': False})
    st.caption('Média simples por intervalo de coleta. Lacunas indicam ausência de dados; não há previsão.')

    st.subheader('Comparação entre combustíveis')
    summary = comparison_sql(local, 'fuel_type', frequency)
    summary = summary.set_index('fuel_type').reindex(selected).reset_index()
    summary['fuel_type'] = summary.fuel_type.map(fuel_label)
    st.dataframe(summary[['fuel_type', 'average', 'latest', 'change_pct', 'latest_n']],
                 hide_index=True, width='stretch', column_config=columns_config())
    st.caption(f'Variação entre {period_label(first, frequency)} e {period_label(last, frequency)}. '
               'Os extremos podem ser parciais. Valores ausentes indicam falta de registros comparáveis.')

    st.divider()
    st.header('Comparação por localidade')
    rank_fuel = st.selectbox('Combustível do ranking', selected, format_func=fuel_label)
    if state == 'Todas':
        field, parent, label = 'state', base, 'Estados brasileiros'
    elif city == 'Todos':
        field, parent, label = 'city', state_scope, f'Municípios de {UF_NAMES.get(state, state)}'
    elif neighborhood is None:
        field, parent, label = 'neighborhood', city_scope, f'Bairros de {city.title()}'
    else:
        field, parent, label = 'station_id', neighborhood_scope, f'Postos de {neighborhood.title()}'
    ranking = comparison_sql(dict(parent, fuels=[rank_fuel]), field, frequency)
    if ranking.empty:
        st.info('Nenhum registro deste combustível na região escolhida.')
    else:
        st.caption(f'{label} · menor preço médio primeiro. Selecione uma linha para detalhar.')
        visible = [field, 'average', 'latest', 'change_pct', 'observations', 'stations']
        if field == 'station_id':
            visible = ['station_name', 'cnpj', 'average', 'latest', 'change_pct', 'observations']
        config = dict(columns_config(), station_name='Posto', cnpj='CNPJ')
        table_key = f'ranking_{state}_{city}_{neighborhood}_{rank_fuel}_{unit}_{start}_{end}_{frequency}'

        def select_place():
            rows = st.session_state[table_key].selection.rows
            if rows and 0 <= rows[0] < len(ranking):
                value = ranking.iloc[rows[0]][field]
                if field == 'state':
                    st.session_state['state_filter'] = value
                    reset_city()
                elif field == 'city':
                    st.session_state['city_filter'] = value
                    reset_neighborhood()
                elif field == 'neighborhood':
                    st.session_state['neighborhood_filter'] = value
                    reset_station()
                else:
                    st.session_state['station_filter'] = value

        st.dataframe(ranking[visible], hide_index=True, width='stretch',
                     height=min(440, 40+35*len(ranking)), key=table_key,
                     on_select=select_place, selection_mode='single-row', column_config=config)
        st.caption(f'Variação: {date_span(ranking, frequency)}. Considere a quantidade de registros na comparação.')

    st.divider()
    if st.checkbox('Consultar registros e exportar CSV'):
        st.caption('Nome e bairro: cadastro mais recente. Bandeira: registrada na data da coleta.')
        search = st.text_input('Buscar posto', placeholder='Nome ou CNPJ').strip()
        detail_scope = dict(local, search=search or None)
        count = int(query_scope('COUNT(*) AS records', detail_scope).records.iloc[0]) if search else int(metrics_row.records)
        if not count:
            st.info('Nenhum registro encontrado.')
        else:
            pages = (count + DETAIL_LIMIT - 1) // DETAIL_LIMIT
            page = int(st.number_input('Página', min_value=1, max_value=pages, value=1,
                                       key=f'page_{state}_{city}_{neighborhood}_{station}_{start}_{end}_{selected}_{unit}_{search}'))
            cols = f'''t.date_day AS date, l.state, l.city, {NEIGHBORHOOD} AS neighborhood,
                s.station_name, s.cnpj, f.observed_brand AS brand, d.fuel_type,
                f.sale_price::double precision AS price, f.unit'''
            order = ' ORDER BY t.date_day DESC, f.station_id, d.fuel_type, f.sale_price, f.source_month, f.observed_brand, f.location_id'
            details = query_scope(cols, detail_scope, order + f' LIMIT {DETAIL_LIMIT} OFFSET {(page-1)*DETAIL_LIMIT}')
            st.dataframe(details, hide_index=True, width='stretch', height=360, column_config={
                'date': st.column_config.DateColumn('Coleta', format='DD/MM/YYYY'),
                'state': 'UF', 'city': 'Município', 'neighborhood': 'Bairro', 'station_name': 'Posto',
                'cnpj': 'CNPJ', 'brand': 'Bandeira observada', 'fuel_type': 'Combustível',
                'price': st.column_config.NumberColumn('Preço (R$)', format='%.2f'), 'unit': 'Unidade'})
            st.caption(f'Página {page} de {number(pages)} · {number(count)} registros na busca.')
            if count > EXPORT_LIMIT:
                st.info(f'Para exportar o recorte completo, reduza os filtros a até {number(EXPORT_LIMIT)} registros. '
                        'A página atual pode ser exportada independentemente do tamanho da busca.')
            st.download_button('Exportar página (CSV)', details.to_csv(index=False, sep=';', decimal=',').encode('utf-8-sig'),
                               file_name=f'fuel_prices_page_{page}.csv', mime='text/csv')
            if count <= EXPORT_LIMIT and st.button('Preparar CSV do recorte'):
                export = query_scope(cols, detail_scope, order + f' LIMIT {EXPORT_LIMIT}')
                st.download_button('Baixar CSV do recorte', export.to_csv(index=False, sep=';', decimal=',').encode('utf-8-sig'),
                                   file_name='fuel_prices.csv', mime='text/csv', on_click='ignore')
except psycopg.Error as exc:
    st.error('A consulta ao PostgreSQL falhou. Verifique se o banco está disponível e tente atualizar os dados.')
    st.caption(f'Tipo do erro: {type(exc).__name__}')
    st.stop()

st.caption('Fonte: ANP · Dados processados pelo Fuel Intelligence Platform (PostgreSQL / dbt).')
