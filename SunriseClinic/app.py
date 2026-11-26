"""Start the clinic system:  python app.py   (then open http://127.0.0.1:5000)"""
import webbrowser

from clinic import create_app

app = create_app()

if __name__ == "__main__":
    print("Open http://127.0.0.1:5000  (press Ctrl+C to stop)")
    webbrowser.open("http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000)    # 127.0.0.1 = reachable from this computer only

