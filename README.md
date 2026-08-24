# Proyecto EDA con Python: campañas de marketing bancario

## Objetivo

Este proyecto realiza un análisis exploratorio de las campañas telefónicas de marketing de una entidad bancaria portuguesa. El objetivo es limpiar y combinar las fuentes disponibles, describir el perfil de los contactos e identificar factores asociados a la contratación de un depósito a plazo.

## Estructura del repositorio

```text
Proyecto_EDA_Banco/
├── data/
│   ├── raw/                 # Datos originales
│   └── processed/           # Dataset limpio y tablas resumen
├── figures/                 # Gráficos generados
├── src/eda_banco.py         # Análisis completo y reproducible
├── requirements.txt
└── README.md
```

## Metodología

1. Carga del CSV con Pandas y lectura de las tres hojas (2012, 2013 y 2014) del Excel.
2. Concatenación de las hojas y creación de una variable que conserva la cohorte de origen.
3. Eliminación de columnas índice accidentales (`Unnamed: 0`) y comprobación de duplicados.
4. Normalización de textos y transformación de las fechas escritas con meses en español.
5. Tratamiento de ausencias: categoría `unknown` para variables cualitativas, `-1` para binarias no informadas y mediana para las variables continuas.
6. Interpretación de `pdays = 999` como “sin contacto previo”; se crea una versión limpia sin confundirlo con 999 días reales.
7. Unión uno a uno mediante `id_` e `ID`, validando que no existan identificadores duplicados.
8. Creación de variables útiles: conversión binaria, grupo de edad, año/mes de contacto y antigüedad del cliente.
9. Estadística descriptiva, agrupaciones, correlaciones y visualizaciones.

## Calidad y transformación de los datos

El archivo bancario contiene 43.000 registros y 24 columnas en bruto. El Excel contiene 43.170 clientes repartidos en tres hojas. Los 43.000 identificadores del archivo de campañas encuentran correspondencia en el fichero de clientes; quedan 170 clientes del Excel sin campaña asociada, por lo que no entran en la unión por la izquierda.

No hay filas ni identificadores duplicados. Sí existen valores ausentes, especialmente en `euribor3m` (9.256), `default` (8.981), `age` (5.120), `education` (1.807), `housing` y `loan` (1.026 cada una). No se eliminan registros porque hacerlo reduciría mucho la muestra. En las variables cualitativas se mantiene explícitamente el desconocimiento; en las continuas se usa la mediana, que es menos sensible a valores extremos.

La documentación menciona `contact_month` y `contact_year`, pero no aparecen en el CSV original. Se reconstruyen a partir de `date`. El archivo sí incluye `latitude` y `longitude`, columnas no detalladas en el enunciado, que se conservan para posibles análisis geográficos posteriores.

## Resultados principales

- La campaña registra 4.844 contrataciones de 43.000 contactos: una conversión global del **11,27 %**. La clase está desequilibrada, pues el 88,73 % no contrata.
- El contacto por móvil alcanza una conversión del **14,74 %**, frente al **5,16 %** del teléfono fijo. No implica causalidad, pero sí señala una diferencia útil para segmentar futuras acciones.
- El resultado de campañas anteriores es uno de los indicadores más claros: quienes tuvieron un éxito previo convierten un **65,32 %**; tras un fracaso anterior, un **14,23 %**; sin antecedente, un **8,82 %**.
- Por profesión, destacan estudiantes (**31,34 %**) y personas jubiladas (**25,20 %**). Los grupos con menor respuesta son trabajadores de cuello azul (**6,89 %**) y servicios (**8,07 %**).
- Las llamadas que terminan en contratación presentan una duración mediana de **449 segundos**, frente a **163 segundos** en las no contrataciones. Esta variable describe muy bien el resultado, pero solo se conoce al finalizar la llamada; por ello no debe utilizarse para seleccionar clientes antes del contacto.
- Las contrataciones necesitaron de media menos intentos en la campaña (2,05) que las no contrataciones (2,63). La insistencia adicional no garantiza una mayor conversión.
- Ingresos, número de menores en el hogar y visitas web muestran medias muy parecidas entre ambos resultados. En este conjunto no parecen ser los principales elementos diferenciadores.

## Conclusiones y recomendaciones

La captación presenta una conversión moderada y muy desigual según el historial de contacto, el canal y determinados perfiles profesionales. La primera prioridad debería ser recuperar clientes con éxito en campañas anteriores y favorecer el canal móvil cuando exista disponibilidad. También resulta razonable adaptar el mensaje a estudiantes y jubilados, sin excluir otros perfiles únicamente por su tasa agregada.

Conviene limitar la presión comercial: más contactos aparecen asociados a peores resultados y pueden deteriorar la experiencia. La duración no debe interpretarse como una causa ni usarse en un modelo previo a la llamada, ya que introduce fuga de información. Finalmente, este EDA identifica asociaciones, no demuestra causalidad; cualquier cambio de estrategia debería validarse mediante una prueba controlada y métricas de conversión, coste y satisfacción.

## Cómo ejecutar el proyecto en Visual Studio Code

1. Abrir esta carpeta en Visual Studio Code.
2. Abrir una terminal y crear un entorno virtual: `python -m venv .venv`.
3. Activarlo en Windows: `.venv\\Scripts\\activate`.
4. Instalar dependencias: `pip install -r requirements.txt`.
5. Ejecutar: `python src/eda_banco.py`.

El programa genera el dataset limpio y las tablas descriptivas dentro de `data/processed`, y guarda cinco gráficos en `figures`.

## Tecnologías

Python, Pandas, NumPy, Matplotlib, Seaborn, OpenPyXL y Visual Studio Code.
