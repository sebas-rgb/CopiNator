# Catálogo de recomendaciones M365

`catalog.sqlite3` contiene el catálogo importado de `Matriz_Preguntas_Pesos_Agentes_M365.xlsx`. El backend en Python puede consultarlo con el módulo estándar `sqlite3`.

- `questions` conserva identificador, orden, bloque de rutina y texto de cada pregunta.
- `agents` conserva el orden de la matriz, la etiqueta corta y la ficha completa del catálogo, incluido el requisito de licencia declarado en el Excel.
- `question_agent_weights` contiene un peso por pareja pregunta–agente, incluidos los ceros.
- `question_metrics` calcula el agente de mayor peso y la diferencia entre los dos pesos más altos. En caso de empate, usa el primer agente en el orden de la matriz, como el Excel.
- `agent_coverage` calcula el número de preguntas con peso principal o secundario y la suma de pesos. El intervalo secundario sigue la fórmula del catálogo, desde 0,15 inclusive hasta 0,80 exclusivo.

Las vistas calculan los indicadores a partir de los pesos. La fila de totales y las celdas de prueba del simulador de puntuación quedan en el Excel.

## Volver a importar

Desde `backend`, con Python 3.10 o superior:

```powershell
python -m pip install -r requirements.txt
python import_matrix.py "C:\Users\USER\Downloads\Matriz_Preguntas_Pesos_Agentes_M365.xlsx"
```

El importador valida el contenido antes de escribir y sustituye el catálogo y la matriz en una transacción. Puedes usar `--db` para guardar la importación en otra base.


## Ejecutar el diagnóstico

Desde la raíz del proyecto:

```powershell
python backend/server.py
```

El servidor local usa la biblioteca estándar de Python y abre SQLite en modo de solo lectura. `openpyxl` solo se necesita para volver a importar la matriz.

`POST /api/diagnosis/round` recibe un objeto con el historial ordenado `answers`. Envía `{"answers":[]}` al inicio y añade una entrada `{"questionId":"Q01","value":"daily"}` por pregunta. El servidor devuelve la siguiente pregunta con sus opciones o el ranking final. Para corregir una respuesta se reenvía el historial sin la última entrada.

El puntaje de un agente es la suma del peso de cada pregunta multiplicado por el factor de la respuesta del simulador. Las opciones son `daily` (+2), `often` (+1), `depends` (0), `rarely` (−1), `never` (−2) y `skip` (0). La afinidad es el puntaje positivo como porcentaje del mejor, con cero para puntajes no positivos. Los empates comparten posición, al igual que en Excel. Los puntajes no positivos se devuelven como «No aplica» y la interfaz muestra los agentes recomendados.
