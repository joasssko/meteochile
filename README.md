# MeteoChile para Home Assistant

![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange.svg)

Integración no oficial con los datos de la **Dirección Meteorológica de Chile** (DMC): mediciones de las estaciones automáticas de la red EMA, pronóstico por ciudad, índice UV y condición actual.

Reemplaza a [meteochile_weather](https://github.com/joasssko/meteochile_weather) y [meteochile_forecast](https://github.com/joasssko/meteochile_forecast), que quedan como repositorios históricos.

## Qué entrega

Al agregar la integración eliges qué quieres sumar. Puedes agregar varias de cada una.

### Estación automática (requiere cuenta)

Usa la API de [Climatología MeteoChile](https://climatologia.meteochile.gob.cl/). Necesitas el email de tu cuenta, tu token y el código nacional de la estación (por ejemplo `330020` para Quinta Normal).

| Sensor | Detalle |
|---|---|
| Temperatura, punto de rocío, humedad | Valores más recientes, con datos cada minuto |
| Presión a nivel del mar | La presión de estación está deshabilitada por defecto |
| Viento, dirección y ráfaga | Promedio de 10 minutos. La API entrega nudos y Home Assistant los muestra en km/h |
| Ráfaga máxima de hoy | |
| Radiación solar (W/m²) | Radiación global instantánea. No es el índice UV |
| Lluvia última hora y últimas 24 horas | Ventanas móviles |
| Lluvia día pluviométrico | Acumulado desde las 12:00 UTC, se reinicia cada día |
| Temperatura máxima y mínima de hoy | Día en hora de Chile |
| Máxima y mínima de 6 horas, lluvia 72 horas | Deshabilitados por defecto |
| Última medición, atraso de los datos | Diagnóstico |
| Problema en la estación | Se enciende si la DMC marca la estación como desactualizada o fuera de servicio. Si está fuera de servicio, las mediciones pasan a no disponibles |

### Ciudad con pronóstico (sin cuenta)

Usa los archivos públicos del sitio de la DMC: `pronostico.js`, `condicionactual.js` y `pronostico_radiacion_uv.js`.

- **Entidad de clima** con pronóstico diario y de día y noche. El día considera los tramos de mañana y tarde; la noche, el tramo de noche y la madrugada siguiente.
- **Condiciones actuales**: si vinculas una estación automática ya agregada, se usan sus datos (temperatura, humedad, punto de rocío, presión, viento y ráfaga). Si no, se usa la observación horaria de la estación de aeródromo elegida (temperatura, humedad, viento y visibilidad). La condición actual sale de esa observación o, si no hay, del pronóstico para el resto del día.
- **Sensores**: índice UV y nivel UV (bajo, moderado, alto, muy alto o extremo), texto del pronóstico para el resto del día y hora de emisión del pronóstico.

La configuración se hace en tres pasos: región, ciudad y estaciones. Se sugiere la estación de aeródromo más cercana. Puedes cambiar las estaciones después en **Configurar**.

## Tarjeta para el panel

La integración trae su propia tarjeta, `custom:meteochile-card`, y la carga sola: no hay que agregar recursos de Lovelace. Aparece como **MeteoChile** al agregar una tarjeta y tiene editor visual.

Muestra la condición actual (de la estación EMA vinculada o del aeródromo), los datos actuales (humedad, viento, ráfaga, presión, UV y lluvia), los cuatro momentos del día (madrugada, mañana, tarde y noche) y el pronóstico diario o de día y noche, con un selector para cambiar entre ambos.

```yaml
type: custom:meteochile-card
entity: weather.santiago_centro
rain_entity: sensor.quinta_normal_lluvia_24_h   # opcional
layout: full            # full o compact
forecast_type: daily    # daily o twice_daily
forecast_days: 7
show_details: true
show_periods: true
show_forecast: true
```

Si después de actualizar la integración ves la versión anterior de la tarjeta, recarga la página sin caché.

## Instalación con HACS (HomeAssistant Marketplace)

1. En HACS (HomeAssistant Marketplace), abre el menú ⋮ y elige **Repositorios personalizados**.
2. Agrega `https://github.com/joasssko/meteochile` con la categoría **Integración**.
3. Busca **MeteoChile**, descárgala y reinicia Home Assistant.
4. Ve a **Ajustes → Dispositivos y servicios → Agregar integración → MeteoChile**.

El dominio interno es `meteochile_cl`, así que puede convivir con otras integraciones de MeteoChile.

## Limitaciones

- El pronóstico parte desde mañana: la DMC publica para hoy solo el estado del resto del día, sin temperaturas.
- Los días 6 y 7, que solo existen para los sectores de Santiago, traen la temperatura como rango en texto. La integración usa el punto medio de cada rango.
- El índice UV es un pronóstico por rango (por ejemplo 8-10). La entidad de clima usa el límite inferior.
- La máxima y la mínima de hoy se calculan con los extremos que entrega la API para el día en hora de Chile. Justo después de reiniciar Home Assistant pueden faltar valores de la madrugada.
- Los archivos públicos no son una API oficial. Si la DMC cambia su formato, la integración puede dejar de funcionar hasta que se actualice.

---

Datos © Dirección Meteorológica de Chile. Este proyecto no está afiliado a la DMC.
