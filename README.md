# Trabot - Telegram Flight Deals Bot

Bot de Telegram que busca ofertas de vuelos por debajo de la media usando APIs de Skyscanner y Amadeus, con análisis IA.

## Uso

```
/search vuelo a japon desde CDMX aeropuerto AICM, días 8 de feb para regresar el 14 de feb
/mysearches   # Ver búsquedas activas
/remove       # Eliminar una búsqueda
```

## Setup

1. Copia `.env.example` a `.env` y configura las variables.
2. `pip install -r requirements.txt`
3. `python -m bot.main`

## Configuración

- `TELEGRAM_BOT_TOKEN`: Token del bot de Telegram (obligatorio)
- `OPENAI_API_KEY`: Para extracción de texto y análisis de ofertas
- `AMADEUS_CLIENT_ID`, `AMADEUS_CLIENT_SECRET`: API Amadeus (principal)
- `SKYSCANNER_API_KEY`: Opcional, para más cobertura

## GitHub Action

El workflow `.github/workflows/flight-scraper.yml` ejecuta cada 4 horas y procesa las búsquedas activas guardadas. Para que el cron envíe resultados, el bot debe estar almacenando búsquedas en una base persistente; en GitHub Actions la base se crea vacía en cada ejecución. Para uso en producción, ejecuta el bot en un servidor con almacenamiento persistente.
