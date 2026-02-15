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

### Option 1: Render (EASIEST - Recommended!)
**Free tier available, deploys in 5 minutes:**

1. Go to https://render.com and sign up (use GitHub login)
2. Click "New +" → "Web Service"
3. Connect your GitHub repository: `GHOST-031/traffic-light-improvised-`
4. Configure:
   - **Name**: `traffic-light-simulator` (or any name)
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python app.py`
5. Click "Create Web Service"
6. Wait 2-3 minutes for deployment
7. Your app will be live at: `https://traffic-light-simulator.onrender.com`

**That's it!** Your app is now live on the internet.

### Option 2: Railway (Also very easy)
1. Go to https://railway.app and sign up with GitHub
2. Click "New Project" → "Deploy from GitHub repo"
3. Select `GHOST-031/traffic-light-improvised-`
4. Railway auto-detects everything and deploys
5. Get your live URL from the dashboard

### Option 3: PythonAnywhere (Good for Python)
1. Sign up at https://www.pythonanywhere.com (free tier)
2. Upload your files or clone from GitHub
3. Configure web app in Web tab
4. Set working directory and WSGI configuration
5. Reload and visit your URL

### Option 4: Heroku
**Note**: Heroku removed free tier, now requires payment
1. Sign up at https://www.heroku.com
2. Install Heroku CLI
3. Deploy:
   ```bash
   heroku login
   heroku create your-app-name
   git push heroku main
   ```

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
