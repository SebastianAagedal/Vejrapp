import pandas as pd
import requests_cache
from retry_requests import retry
import openmeteo_requests
from nicegui import ui
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# 1. Hent data fra Open-Meteo API'et
cache_session = requests_cache.CachedSession('.cache', expire_after=3600)
retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
openmeteo = openmeteo_requests.Client(session=retry_session)

# API_URL til Copenhagen for NO2 og CO2 i 5 dage forecast
url = "https://air-quality-api.open-meteo.com/v1/air-quality?latitude=55.6759&longitude=12.5655&hourly=nitrogen_dioxide,carbon_dioxide"
params = {
    "latitude": 52.52,
    "longitude": 13.41,
    "hourly": ["nitrogen_dioxide", "carbon_dioxide"],
    "current": "european_aqi",
}

responses = openmeteo.weather_api(url, params=params)
response = responses[0]

# Henter det nuværende European AQI tal
current = response.Current()
current_aqi = current.Variables(0).Value()

# Behandler hourly data
hourly = response.Hourly()
hourly_nitrogen_dioxide = hourly.Variables(0).ValuesAsNumpy()
hourly_carbon_dioxide = hourly.Variables(1).ValuesAsNumpy()

hourly_data = {
    "date": pd.date_range(
        start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
        end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
        freq=pd.Timedelta(seconds=hourly.Interval()),
        inclusive="left"
    )
}
hourly_data["nitrogen_dioxide"] = hourly_nitrogen_dioxide
hourly_data["carbon_dioxide"] = hourly_carbon_dioxide
df = pd.DataFrame(data=hourly_data)


# funktion til en fælles menu på alle sider
def menu():
    with ui.header().classes("bg-slate-800 text-white items-center justify-between"):
        ui.label("Air Quality App").classes("text-lg font-bold")
        with ui.row():
            ui.link("Grafer", "/").classes("text-white no-underline hover:underline")
            ui.link("Data", "/data").classes("text-white no-underline hover:underline")


# Forsiden med graferne
@ui.page('/')
def main_page():
    menu()  # Indsætter menuen i toppen

    ui.label("Air Quality Forecast App").classes("text-h4 font-bold")
    ui.label("Data from Open-Meteo API (Copenhagen)").classes("text-subtitle1 text-gray-600")

    fig = make_subplots(rows=1)
    plot = ui.plotly(fig).classes("w-full h-96")

    def make_no2_plot():
        plot.figure.data = ()
        fig.add_trace(go.Scatter(x=df["date"], y=df["nitrogen_dioxide"], name="NO₂"))
        plot.update()
        ui.notify("Nitrogen dioxide (NO₂) updated")

    def make_co2_plot():
        plot.figure.data = ()
        fig.add_trace(go.Scatter(x=df["date"], y=df["carbon_dioxide"], name="CO₂", line=dict(color='firebrick')))
        plot.update()
        ui.notify("Carbon dioxide (CO₂) updated")

    with ui.row().classes("gap-2"):
        ui.button("Show Nitrogen Dioxide (NO2)", on_click=make_no2_plot).classes("bg-blue-500 text-white")
        ui.button("Show Carbon Dioxide (CO2)", on_click=make_co2_plot).classes("bg-red-500 text-white")


# Den nye side med raw data
@ui.page('/data')
def data_page():
    menu()  # Indsætter menuen i toppen

    ui.label("Rådata og Nuværende Status").classes("text-h4 font-bold")

    # Viser det 'current' tal jeg allerede hentede i min API-parametre
    with ui.card().classes("my-4 p-4 bg-blue-50"):
        ui.label(f"Nuværende European AQI i Copenhagen: {current_aqi:.1f}").classes("text-h6 font-semibold")
        ui.label("Jo lavere tallet er, jo bedre er luftkvaliteten.").classes("text-sm text-gray-600")

    # Viser de første 10 rækker af min DataFrame som en tabel
    ui.label("De næste 10 timers målinger:").classes("text-h6 mt-4")
    # Konverterer dato til tekst, så NiceGUI tabellen kan vise den pænt
    display_df = df.head(10).copy()
    display_df["date"] = display_df["date"].dt.strftime("%Y-%m-%d %H:%M")

    ui.table.from_pandas(display_df).classes("w-full")


ui.run()