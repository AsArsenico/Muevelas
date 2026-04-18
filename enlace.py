import concurrent.futures
from flask import Flask, request, jsonify
from flask_cors import CORS
from generador_preguntas import generar_pregunta_trivia 
from crear_vector_almacenamiento import guardar_libro_con_tematica 
from crear_vector_almacenamiento import get_vector_db #BORRAR?#

app = Flask(__name__)
CORS(app)

cache_preguntas = {}

def tarea_generar(tematica):
    """Función auxiliar para el hilo paralelo"""
    return generar_pregunta_trivia(tematica)

@app.route('/preparar-partida', methods=['POST'])
def preparar_partida():
    data = request.get_json()
    tematica = data.get('tematica', 'historia de mexico').lower()
    cantidad = data.get('cantidad', 10)

    if tematica not in cache_preguntas:
        cache_preguntas[tematica] = []

    print(f"--- Iniciando generación paralela de {cantidad} preguntas para: {tematica} ---")

    with concurrent.futures.ThreadPoolExecutor() as executor:

        futuros = [executor.submit(tarea_generar, tematica) for _ in range(cantidad)]
        
        for f in concurrent.futures.as_completed(futuros):
            pregunta = f.result()
            if pregunta:
                cache_preguntas[tematica].append(pregunta)

    return jsonify({"mensaje": f"Bodega lista con {len(cache_preguntas[tematica])} preguntas"}), 200

@app.route('/ver-bodega', methods=['GET'])
def ver_bodega():
    return jsonify({
        "estado_bodega": {
            tematica: {
                "cantidad": len(preguntas),
                "contenido": preguntas
            } for tematica, preguntas in cache_preguntas.items()
        }
    })

@app.route('/pregunta', methods=['GET'])
def get_trivia():
    tematica = request.args.get('tematica', 'historia de mexico')
    print(f"Solicitud recibida para: {tematica}")
    
    pregunta = generar_pregunta_trivia(tematica)
    
    if pregunta:
        return jsonify(pregunta), 200
    return jsonify({"error": "No se pudo generar la pregunta"}), 500

@app.route('/agregar-libro', methods=['POST'])
def add_book():
    data = request.get_json()
    archivo = data.get('archivo')
    categoria = data.get('categoria')

    if not archivo or not categoria:
        return jsonify({"error": "Datos incompletos"}), 400

    try:
        guardar_libro_con_tematica(archivo, categoria)
        return jsonify({"mensaje": "Libro procesado exitosamente"}), 201
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    #
    print("Pre-cargando base de datos...")
    get_vector_db() 
    #
    app.run(host='0.0.0.0', port=5000, debug=True)