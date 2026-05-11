import os
import json
from fpdf import FPDF

OUTPUT_DIR = ".output"

def ensure_output_dir():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

def save_summary(content: str, filename: str) -> str:
    """
    Génère un fichier PDF contenant un résumé ou tout autre contenu textuel.
    """
    ensure_output_dir()
    if not filename.endswith(".pdf"):
        if filename.endswith(".txt"):
            filename = filename[:-4] + ".pdf"
        else:
            filename += ".pdf"
    
    file_path = os.path.join(OUTPUT_DIR, filename)
    
    try:
        pdf = FPDF()
        
        # Tentative d'utilisation d'une police Unicode (Arial sur Windows)
        font_path = "C:/Windows/Fonts/Arial.ttf"
        if os.path.exists(font_path):
            pdf.add_font("ArialUnicode", style="", fname=font_path)
            pdf.set_font("ArialUnicode", size=12)
            font_family = "ArialUnicode"
        else:
            pdf.set_font("Helvetica", size=12)
            font_family = "Helvetica"
            
        pdf.add_page()
        
        # Titre
        pdf.set_font(font_family, style="B" if font_family == "Helvetica" else "", size=16)
        pdf.cell(200, 10, txt="Résumé du Document", ln=True, align='C')
        pdf.ln(10)
        
        # Contenu
        pdf.set_font(font_family, size=12)
        # Multi_cell handles line breaks and page wrapping
        # En cas d'échec de la police Unicode, on nettoie les caractères problématiques
        safe_content = content.encode('utf-8', 'replace').decode('utf-8')
        pdf.multi_cell(0, 10, txt=safe_content)
        
        pdf.output(file_path)
        return f"Fichier PDF créé avec succès : {file_path}"
    except Exception as e:
        return f"Erreur lors de la création du PDF : {str(e)}"

def generate_quiz(quiz_json: str, filename: str) -> str:
    """
    Generates an interactive HTML quiz from a JSON string.
    The JSON should be a list of objects with 'question', 'options' (list), and 'correct_answer' (index).
    """
    ensure_output_dir()
    if not filename.endswith(".html"):
        filename += ".html"
    
    try:
        quiz_data = json.loads(quiz_json)
    except Exception as e:
        return f"Erreur lors de la lecture des données du quiz : {str(e)}"

    html_content = f"""
    <!DOCTYPE html>
    <html lang="fr">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Quiz Interactif</title>
        <style>
            body {{ font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background-color: #f4f7f6; color: #333; line-height: 1.6; padding: 20px; }}
            .container {{ max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 12px; box-shadow: 0 4px 6px rgba(0,0,0,0.1); }}
            h1 {{ color: #2c3e50; text-align: center; border-bottom: 2px solid #3498db; padding-bottom: 10px; }}
            .question {{ margin-bottom: 25px; padding: 15px; border-left: 5px solid #3498db; background: #ebf5fb; }}
            .options {{ list-style-type: none; padding: 0; }}
            .option {{ margin-bottom: 10px; }}
            input[type="radio"] {{ margin-right: 10px; cursor: pointer; }}
            button {{ display: block; width: 100%; padding: 12px; background-color: #3498db; color: white; border: none; border-radius: 6px; font-size: 18px; cursor: pointer; margin-top: 20px; transition: background 0.3s; }}
            button:hover {{ background-color: #2980b9; }}
            #result {{ margin-top: 30px; padding: 20px; border-radius: 8px; display: none; text-align: center; font-weight: bold; font-size: 20px; }}
            .correct {{ background-color: #d4edda; color: #155724; border: 1px solid #c3e6cb; }}
            .incorrect {{ background-color: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>🧠 Quiz d'Auto-Évaluation</h1>
            <div id="quiz"></div>
            <button onclick="calculateScore()">Soumettre mes réponses</button>
            <div id="result"></div>
        </div>

        <script>
            const quizData = {json.dumps(quiz_data)};
            const quizContainer = document.getElementById('quiz');

            function loadQuiz() {{
                quizData.forEach((q, index) => {{
                    const qDiv = document.createElement('div');
                    qDiv.className = 'question';
                    qDiv.innerHTML = `<p><strong>${{index + 1}}. ${{q.question}}</strong></p>`;
                    
                    const optionsUl = document.createElement('ul');
                    optionsUl.className = 'options';
                    
                    q.options.forEach((opt, oIndex) => {{
                        const li = document.createElement('li');
                        li.className = 'option';
                        li.innerHTML = `
                            <label>
                                <input type="radio" name="q${{index}}" value="${{oIndex}}">
                                ${{opt}}
                            </label>
                        `;
                        optionsUl.appendChild(li);
                    }});
                    
                    qDiv.appendChild(optionsUl);
                    quizContainer.appendChild(qDiv);
                }});
            }}

            function calculateScore() {{
                let score = 0;
                quizData.forEach((q, index) => {{
                    const selected = document.querySelector(`input[name="q${{index}}"]:checked`);
                    if (selected && parseInt(selected.value) === q.correct_answer) {{
                        score++;
                    }}
                }});

                const resultDiv = document.getElementById('result');
                resultDiv.style.display = 'block';
                const percentage = (score / quizData.length) * 100;
                
                if (percentage >= 70) {{
                    resultDiv.className = 'correct';
                    resultDiv.innerHTML = `Bravo ! Votre score : ${{score}} / ${{quizData.length}} (${{percentage.toFixed(1)}}%)`;
                }} else {{
                    resultDiv.className = 'incorrect';
                    resultDiv.innerHTML = `Continuez vos efforts ! Votre score : ${{score}} / ${{quizData.length}} (${{percentage.toFixed(1)}}%)`;
                }}
            }}

            loadQuiz();
        </script>
    </body>
    </html>
    """
    
    file_path = os.path.join(OUTPUT_DIR, filename)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    return f"Quiz interactif généré avec succès : {file_path}"
