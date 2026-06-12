import os
# Point the backend at the local simulator BEFORE app/config import.
os.environ["ESP32_BASE_URL"] = "http://127.0.0.1:8080"

import app  # noqa: E402

app.start_background_threads()
app.app.run(host="127.0.0.1", port=5000, debug=False, threaded=True, use_reloader=False)
