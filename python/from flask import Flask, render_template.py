from flask import Flask, render_template

# Setting template_folder to '.' allows Flask to find index.html and portal.html in the same directory
app = Flask(__name__, template_folder='.')

@app.route('/')
def index():
    # Serves the Single Page Application
    return render_template('index.html')

@app.route('/portal')
def portal():
    # Serves the User Registration and Self-Access Portal
    return render_template('portal.html')

if __name__ == '__main__':
    # Set to debug=True for development
    app.run(host='0.0.0.0', port=5000, debug=True)
