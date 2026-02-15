# Traffic Light Simulator - Web Version

Your traffic light simulator is now ready for the web! Here's how to set it up and deploy it.

## Local Setup

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run locally:**
   ```bash
   python app.py
   ```
   Then visit `http://localhost:5000` in your browser.

## Deployment Options

### Option 1: Heroku (Free tier available)
1. Create account at https://www.heroku.com
2. Install Heroku CLI
3. Create `Procfile` in project root:
   ```
   web: python app.py
   ```
4. Deploy:
   ```bash
   heroku login
   heroku create your-app-name
   git push heroku main
   ```

### Option 2: PythonAnywhere (Very easy for beginners)
1. Sign up at https://www.pythonanywhere.com
2. Upload your files
3. Configure web app settings
4. Done!

### Option 3: Render (Easy, free tier available)
1. Sign up at https://render.com
2. Connect GitHub repository
3. Create new Web Service
4. Point to `app.py` as start command
5. Deploy

### Option 4: AWS/Azure/Google Cloud
See docs for each platform - more complex but more scalable.

## What Changed

- Removed Tkinter UI (desktop-only)
- Converted `TrafficController` class to work without UI
- Created Flask web server with API endpoints
- Built HTML5 Canvas frontend that mirrors original design
- Same simulation logic, now accessible via web!

## Integration with Your Portfolio

Add this to your portfolio site:
```html
<iframe src="https://your-deployed-app.com" width="900" height="350"></iframe>
```

Or link to it as a standalone project.
