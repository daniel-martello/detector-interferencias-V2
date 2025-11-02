# Gráficos de Frecuencias SMA

Este directorio contiene gráficos de espectro de frecuencia generados a partir de los datos SMA (Spectrum Monitoring and Analysis).

## Estructura

- **SMA_1/**: 10 gráficos de la carpeta SMA 1
- **SMA_13/**: 10 gráficos de la carpeta SMA 13

## Contenido de los Gráficos

Cada gráfico muestra:
- **Eje X**: Frecuencia en Hz (formato científico)
- **Eje Y**: Nivel de señal en dB
- **Datos**: Mediciones de espectro de radiofrecuencia

## Información Técnica

- **Formato de archivos originales**: Archivos de texto con columnas separadas por tabulador
- **Formato decimal**: Los archivos originales usan comas como separador decimal (formato europeo)
- **Resolución**: 150 DPI para alta calidad
- **Tamaño**: 12x6 pulgadas para buena visualización

## Archivos Procesados

### SMA 1
- 10 gráficos de 51 archivos disponibles
- Rango de tiempo: 2025-06-04 13:54:22 a 13:55:52

### SMA 13  
- 10 gráficos de 137 archivos disponibles
- Rango de tiempo: 2025-06-04 13:54:46 a 14:14:38

## Uso

Estos gráficos permiten analizar:
- Patrones de frecuencia en las mediciones SMA
- Comparar diferentes momentos de captura
- Identificar anomalías o características específicas del espectro
- Visualizar la distribución de niveles de señal

## Generación

Los gráficos fueron generados automáticamente usando el script `plot_sma_frequencies.py` que:
1. Lee archivos de texto con formato europeo (comas decimales)
2. Convierte los datos a formato numérico estándar
3. Genera gráficos con matplotlib
4. Organiza los resultados por carpeta SMA


