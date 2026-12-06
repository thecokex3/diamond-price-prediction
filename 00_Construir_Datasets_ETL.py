"""Genera los dos Excel desde datos REALES de ggplot2/plotnine y documenta el ETL.

Ejecución: python 00_Construir_Datasets_ETL.py
Requiere: plotnine, pandas, numpy, artifact_tool
Fuente: https://ggplot2.tidyverse.org/reference/diamonds.html
Selección reproducible: filas 1, 11, 21, ... (muestreo sistemático cada 10 filas)
No se introducen registros, nulos ni anomalías sintéticas.
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
import pandas as pd
from plotnine.data import diamonds
from artifact_tool import Workbook, SpreadsheetFile

RAIZ = Path(__file__).resolve().parent
URL = 'https://ggplot2.tidyverse.org/reference/diamonds.html'
FRECUENCIA = 10
NOMBRES = {
    'carat': 'quilates', 'cut': 'corte', 'color': 'color', 'clarity': 'pureza',
    'depth': 'profundidad_pct', 'table': 'tabla_pct', 'price': 'precio_usd',
    'x': 'largo_mm', 'y': 'ancho_mm', 'z': 'alto_mm'
}
ORDEN = list(NOMBRES)
CORTES = ['Fair', 'Good', 'Very Good', 'Premium', 'Ideal']
COLORES = list('DEFGHIJ')
PUREZAS = ['I1', 'SI2', 'SI1', 'VS2', 'VS1', 'VVS2', 'VVS1', 'IF']
DICCIONARIO = [
    ('indice_fuente', 'Fila de origen en el dataset completo (1 a 53940)', 'Entero', 'No usar como predictor'),
    ('quilates', 'Peso de la gema en quilates', 'Decimal', 'Debe ser positivo'),
    ('corte', 'Categoría de calidad del corte', 'Categoría', ', '.join(CORTES)),
    ('color', 'Grado de color de D (mejor) a J', 'Categoría', ', '.join(COLORES)),
    ('pureza', 'Grado de claridad de I1 a IF', 'Categoría', ', '.join(PUREZAS)),
    ('profundidad_pct', 'Profundidad geométrica expresada como porcentaje', 'Porcentaje', 'Se contrasta con 200 × alto / (largo + ancho)'),
    ('tabla_pct', 'Ancho relativo de la tabla superior, en porcentaje', 'Porcentaje', 'No es precio ni una fecha'),
    ('precio_usd', 'Precio observado, variable objetivo de regresión', 'USD', 'Debe ser positivo'),
    ('largo_mm', 'Largo medido en milímetros', 'mm', 'Debe ser positivo y <= 15 mm'),
    ('ancho_mm', 'Ancho medido en milímetros', 'mm', 'Debe ser positivo y <= 15 mm'),
    ('alto_mm', 'Altura medida en milímetros', 'mm', 'Debe ser positivo y <= 12 mm'),
]

def matriz(df: pd.DataFrame) -> list[list]:
    """Convierte categorías numpy en escalares simples para artifact_tool."""
    out = []
    for row in df.itertuples(index=False, name=None):
        out.append([v.item() if hasattr(v, 'item') and not isinstance(v, str) else v for v in row])
    return out


def cabecera(ws, columnas, nfilas):
    letra_ultima = chr(64 + len(columnas))
    ws.get_range(f'A1:{letra_ultima}1').values = [list(columnas)]
    estilo = {
        'fill': '#17365E', 'font': {'color': '#FFFFFF', 'bold': True, 'size': 11},
        'row_height': 28, 'vertical_alignment': 'center',
        'horizontal_alignment': 'center'
    }
    ws.get_range(f'A1:{letra_ultima}1').format = estilo
    ws.freeze_panes.freeze_rows(1)
    ws.get_range(f'A1:{letra_ultima}{nfilas+1}').format.row_height = 20
    ws.get_range(f'A1:{letra_ultima}1').format.row_height = 29
    for col in range(len(columnas)):
        ltr = chr(65 + col)
        ws.get_range(f'{ltr}:{ltr}').format.column_width = 17
    for col, name in enumerate(columnas):
        if name in ['cut','clarity','corte','pureza','indice_fuente']:
            ws.get_range(f'{chr(65+col)}:{chr(65+col)}').format.column_width = 20
    # Los datos originales se conservan; no se alteran ni agregan nulos.


def registrar_origen(ws, n):
    items = [
        ['FICHA DE PROCEDENCIA Y REPRODUCIBILIDAD', ''],
        ['Dataset', 'diamonds de ggplot2 (distribuido también en plotnine)'],
        ['Fuente verificable', URL],
        ['Documentación secundaria', 'https://plotnine.org/reference/diamonds.html'],
        ['Universo del dataset', '53.940 observaciones, 10 variables'],
        ['Selección entregada', f'{n} observaciones REALES, una cada {FRECUENCIA} filas del archivo completo'],
        ['Método', 'Selección sistemática determinista; no se crearon registros artificiales'],
        ['Unidad monetaria', 'USD nominales de los datos originales; NO son precios de 2026'],
        ['Variable objetivo', 'price / precio_usd'],
        ['Limitación', 'No incorpora impuestos, fecha de venta, tienda ni valor actual de mercado'],
        ['Ejecución', 'python 00_Construir_Datasets_ETL.py'],
    ]
    ws.get_range('A1:B11').values=items
    ws.get_range('A1:B1').format={'fill':'#17365E','font':{'bold':True,'color':'#FFFFFF','size':12},'row_height':29}
    ws.get_range('A:A').format.column_width=29
    ws.get_range('B:B').format.column_width=90
    ws.get_range('B2:B11').format.wrap_text=True
    ws.get_range('A2:A11').format.font.bold=True


def guardar_excel_raw(raw):
    libro=Workbook.create()
    ws=libro.worksheets.add('Datos_originales')
    cols=list(raw.columns)
    ws.get_range_by_indexes(1,0,len(raw),len(cols)).values=matriz(raw)
    cabecera(ws,cols,len(raw))
    ws.get_range(f'E2:F{len(raw)+1}').set_number_format('0.0')
    ws.get_range(f'A2:A{len(raw)+1}').set_number_format('0.00')
    info=libro.worksheets.add('Fuente_y_metodo'); registrar_origen(info,len(raw))
    destino=RAIZ/'01_Dataset_Sin_ETL.xlsx'
    SpreadsheetFile.export_xlsx(libro).save(str(destino))
    return destino


def ejecutar_etl(raw):
    df=raw.copy()
    motivo=[]
    for i, r in df.iterrows():
        errores=[]
        vals=[r['carat'],r['depth'],r['table'],r['price'],r['x'],r['y'],r['z']]
        if pd.isna(vals).any() or any(pd.isna(r[c]) for c in ['cut','color','clarity']):
            errores.append('valor nulo')
        if r['carat']<=0 or r['price']<=0:
            errores.append('peso o precio no positivo')
        if r['x']<=0 or r['y']<=0 or r['z']<=0:
            errores.append('dimensión igual a cero / negativa')
        if r['x']>15 or r['y']>15 or r['z']>12:
            errores.append('dimensión implausible')
        if r['cut'] not in CORTES or r['color'] not in COLORES or r['clarity'] not in PUREZAS:
            errores.append('categoría desconocida')
        if r['x']>0 and r['y']>0 and r['z']>0 and abs(r['depth']-200*r['z']/(r['x']+r['y']))>3:
            errores.append('profundidad inconsistente (>3 puntos porcentuales)')
        motivo.append('; '.join(errores))
    df['motivo_descarte']=motivo
    invalidos=df[df['motivo_descarte']!=''].copy()
    limpios=df[df['motivo_descarte']==''].drop(columns='motivo_descarte').copy()
    limpios.insert(0,'indice_fuente',np.arange(len(df))[df['motivo_descarte']=='']*FRECUENCIA+1)
    limpios=limpios.rename(columns=NOMBRES)
    expected=['indice_fuente']+list(NOMBRES.values())
    limpios=limpios[expected]
    # Conservamos duplicados si existiesen: sin identificador de joya, dos gemas pueden compartir valores.
    # No se realiza imputación al no haber valores nulos en esta muestra real.
    assert len(limpios)+len(invalidos)==len(raw)
    assert len(limpios)>=300 and len(limpios.columns)>=10
    assert limpios['precio_usd'].min()>0
    assert ((limpios[['largo_mm','ancho_mm','alto_mm']]>0).all().all())
    return limpios, invalidos


def guardar_excel_etl(limpios, invalidos, original):
    libro=Workbook.create()
    ws=libro.worksheets.add('Datos_ETL')
    ws.get_range_by_indexes(1,0,len(limpios),len(limpios.columns)).values=matriz(limpios)
    cabecera(ws,list(limpios.columns),len(limpios))
    ws.get_range(f'B2:B{len(limpios)+1}').set_number_format('0.00')
    ws.get_range(f'H2:H{len(limpios)+1}').set_number_format('#,##0')
    audit=libro.worksheets.add('Auditoria_ETL')
    resumen=[
      ['AUDITORÍA DEL TRATAMIENTO', 'RESULTADO'],
      ['Registros originales (muestra)', int(len(original))],
      ['Registros válidos finales', int(len(limpios))],
      ['Registros descartados', int(len(invalidos))],
      ['Valores nulos originales', int(original.isna().sum().sum())],
      ['Filas completamente duplicadas', int(original.duplicated().sum())],
      ['Regla 1', 'Positividad de quilates, precio y dimensiones'],
      ['Regla 2', 'Largo/ancho <= 15 mm, alto <= 12 mm'],
      ['Regla 3', 'Error entre profundidad declarada/calculada <= 3 puntos porcentuales'],
      ['Regla 4', 'Categorías permitidas según documentación de ggplot2'],
      ['Tratamiento de nulos', 'Sin imputación: no hay nulos en la muestra'],
      ['Tratamiento de duplicados', 'No eliminados automáticamente; una fila no identifica una gema única'],
      ['Técnica', 'Filtrado de filas implausibles + estandarización de nombres/orden de campos'],
      ['Fuga de datos', 'El precio se usa solo como objetivo; indice_fuente se excluye como predictor'],
    ]
    audit.get_range('A1:B14').values=resumen
    audit.get_range('A1:B1').format={'fill':'#17365E','font':{'bold':True,'color':'#FFFFFF','size':12},'row_height':28}
    audit.get_range('A:A').format.column_width=39
    audit.get_range('B:B').format.column_width=87
    audit.get_range('B2:B14').format.wrap_text=True
    audit.get_range('A2:A14').format.font.bold=True
    audit.get_range('A16:D16').values=[['INDICE FUENTE','MOTIVO DE EXCLUSIÓN','PRECIO USD','DIMENSIONES x/y/z (mm)']]
    audit.get_range('A16:D16').format={'fill':'#B71C1C','font':{'bold':True,'color':'#FFFFFF'}}
    for j, (idx, r) in enumerate(invalidos.iterrows(),start=17):
        audit.get_range(f'A{j}:D{j}').values=[[int(idx*FRECUENCIA+1),r['motivo_descarte'],int(r['price']),f"{r['x']} / {r['y']} / {r['z']}"]]
    audit.get_range('C:C').format.column_width=18
    audit.get_range('D:D').format.column_width=25
    dic=libro.worksheets.add('Diccionario')
    dic.get_range('A1:D1').values=[['VARIABLE', 'SIGNIFICADO', 'TIPO', 'CONTROL / USO']]
    dic.get_range_by_indexes(1,0,len(DICCIONARIO),4).values=[list(x) for x in DICCIONARIO]
    dic.get_range('A1:D1').format={'fill':'#17365E','font':{'bold':True,'color':'#FFFFFF','size':12},'row_height':27}
    for l,w in zip('ABCD',[25,63,18,78]):dic.get_range(f'{l}:{l}').format.column_width=w
    dic.get_range('B2:D12').format.wrap_text=True
    origen=libro.worksheets.add('Fuente_y_metodo'); registrar_origen(origen,len(original))
    destino=RAIZ/'02_Dataset_Con_ETL.xlsx'
    SpreadsheetFile.export_xlsx(libro).save(str(destino))
    return destino


def main():
    # La dependencia plotnine incluye el dataset local; no se necesita descargarlo ni generar datos aleatorios.
    base=diamonds.iloc[::FRECUENCIA].copy().reset_index(drop=True)
    raw=base[ORDEN].copy()
    for c in ['cut','color','clarity']:raw[c]=raw[c].astype(str)
    assert len(diamonds)==53940 and len(raw)==5394 and raw.shape[1]==10
    assert raw.notna().all().all()
    archivo_raw=guardar_excel_raw(raw)
    limpios,invalidos=ejecutar_etl(raw)
    archivo_etl=guardar_excel_etl(limpios,invalidos,raw)
    salida=RAIZ/'salidas'/'etl'; salida.mkdir(parents=True, exist_ok=True)
    invalidos.insert(0,'indice_fuente', invalidos.index*FRECUENCIA+1)
    invalidos.to_csv(salida/'registros_excluidos.csv',index=False,encoding='utf-8-sig')
    auditoria={'fuente':URL,'universo':53940,'salto_sistematico':FRECUENCIA,
               'original_filas':len(raw),'original_columnas':raw.shape[1],
               'etl_filas':len(limpios),'etl_columnas':limpios.shape[1],
               'nulos_originales':int(raw.isna().sum().sum()),
               'duplicados_exactos_originales':int(raw.duplicated().sum()),
               'filas_descartadas':len(invalidos),'indices_descartados':invalidos.indice_fuente.to_list()}
    (salida/'auditoria.json').write_text(json.dumps(auditoria,indent=2,ensure_ascii=False),encoding='utf-8')
    print('Archivo original:',archivo_raw)
    print('Archivo ETL:',archivo_etl)
    print('Auditoria:',json.dumps(auditoria,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
