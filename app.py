from flask import Flask, render_template, request, jsonify
import solver

app = Flask(__name__)

FACE_NAMES = {
    'U': 'Blanc (Haut)',
    'R': 'Rouge (Droite)',
    'F': 'Vert (Devant)',
    'D': 'Jaune (Bas)',
    'L': 'Orange (Gauche)',
    'B': 'Bleu (Derrière)'
}


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/solve', methods=['POST'])
def solve():
    data = request.get_json()
    cube_string = (data.get('cube_string') or '').upper().strip()

    if len(cube_string) != 54:
        return jsonify({'error': f'Chaîne invalide : {len(cube_string)} caractères au lieu de 54'}), 400

    invalid_chars = set(cube_string) - set('URFDLB')
    if invalid_chars:
        return jsonify({'error': f'Caractères non reconnus : {", ".join(invalid_chars)}'}), 400

    for face, name in FACE_NAMES.items():
        count = cube_string.count(face)
        if count != 9:
            return jsonify({'error': f'La couleur {name} apparaît {count} fois (attendu : 9)'}), 400

    expected_centers = 'URFDLB'
    actual_centers = ''.join(cube_string[i] for i in [4, 13, 22, 31, 40, 49])
    if sorted(actual_centers) != sorted(expected_centers):
        return jsonify({'error': 'Les pièces centrales sont incorrectes'}), 400

    try:
        solution = solver.solve(cube_string).strip()
        moves = solution.split() if solution else []
        return jsonify({'solution': solution, 'moves': moves, 'move_count': len(moves)})
    except Exception as e:
        return jsonify({'error': f'Cube invalide ou insolvable : {e}'}), 400


if __name__ == '__main__':
    app.run(debug=True, port=5000)
