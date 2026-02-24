from fastapi import FastAPI, Request, Form, Cookie, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from typing import Optional
import pickle
import secrets
from datetime import datetime, timedelta
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Fix: Only import what exists
from backend.database import users_collection, sessions_collection, password_resets_collection
from backend.auth import hash_password, verify_password
from backend.models import UserRegister  # Only import existing models
from backend.ml.preprocess import clean_text

app = FastAPI()

# Static & templates
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")
templates = Jinja2Templates(directory="frontend/templates")

# Load model
model = pickle.load(open("backend/model/classifier.pkl", "rb"))
vectorizer = pickle.load(open("backend/model/vectorizer.pkl", "rb"))

# Session helper functions
def create_session(user_id: str, username: str):
    """Create a new session for user"""
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(days=7)
    
    sessions_collection.insert_one({
        "token": token,
        "user_id": user_id,
        "username": username,
        "expires_at": expires_at
    })
    return token

def get_user_from_token(token: str):
    """Get user from session token"""
    if not token:
        return None
    session = sessions_collection.find_one({
        "token": token,
        "expires_at": {"$gt": datetime.utcnow()}
    })
    return session if session else None

def delete_session(token: str):
    """Delete session (logout)"""
    sessions_collection.delete_one({"token": token})

# Email helper function
def send_password_reset_email(email: str, token: str):
    """Send password reset email"""
    # Configure your email settings
    sender_email = "your-email@gmail.com"  # Replace with your email
    sender_password = "your-app-password"   # Replace with app password
    reset_link = f"http://localhost:8000/reset-password?token={token}"
    
    message = MIMEMultipart("alternative")
    message["Subject"] = "Password Reset Request - CommentGuard AI"
    message["From"] = sender_email
    message["To"] = email
    
    # Create HTML content
    html = f"""
    <html>
      <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; padding: 20px;">
        <div style="background: linear-gradient(135deg, #7C3AED, #C084FC); padding: 30px; border-radius: 10px; text-align: center;">
          <h1 style="color: white; margin-bottom: 10px;">🔐 Password Reset Request</h1>
        </div>
        
        <div style="background: white; padding: 30px; border-radius: 10px; margin-top: 20px; box-shadow: 0 5px 20px rgba(0,0,0,0.1);">
          <p style="color: #1F2937; font-size: 16px;">Hello,</p>
          <p style="color: #4B5563; font-size: 16px;">We received a request to reset your password for your CommentGuard AI account.</p>
          
          <div style="text-align: center; margin: 30px 0;">
            <a href="{reset_link}" style="background: #7C3AED; color: white; padding: 15px 40px; text-decoration: none; border-radius: 8px; font-weight: 600; display: inline-block;">Reset Password</a>
          </div>
          
          <p style="color: #6B7280; font-size: 14px;">This link will expire in 1 hour.</p>
          <p style="color: #6B7280; font-size: 14px;">If you didn't request this, please ignore this email.</p>
          
          <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 30px 0;">
          
          <p style="color: #9CA3AF; font-size: 12px;">CommentGuard AI - Safer communities through AI</p>
        </div>
      </body>
    </html>
    """
    
    part = MIMEText(html, "html")
    message.attach(part)
    
    # Send email
    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(sender_email, sender_password)
        server.sendmail(sender_email, email, message.as_string())
        server.quit()
        return True
    except Exception as e:
        print(f"Email error: {e}")
        return False

# Improved comment analysis function
def analyze_comment(comment: str):
    """Analyze comment with better categories"""
    # Clean text
    cleaned = clean_text(comment)
    
    # Get prediction from model
    data = vectorizer.transform([cleaned])
    result = model.predict(data)[0]
    
    # Get confidence score
    proba = model.predict_proba(data)[0]
    confidence = max(proba) * 100
    
    # Define keywords for better classification
    hate_keywords = ['hate', 'racist', 'sexist', 'fuck you', 'kill yourself', 'die', 'stupid']
    toxic_keywords = ['shit', 'damn', 'hell', 'idiot', 'dumb', 'loser']
    obscene_keywords = ['fuck', 'ass', 'bitch', 'cunt', 'dick', 'porn', 'sex']
    
    # Override based on keywords if needed
    comment_lower = comment.lower()
    
    if any(word in comment_lower for word in hate_keywords):
        final_result = "hate"
    elif any(word in comment_lower for word in obscene_keywords):
        final_result = "obscene"
    elif any(word in comment_lower for word in toxic_keywords):
        final_result = "toxic"
    else:
        final_result = result
    
    return {
        "category": final_result,
        "confidence": round(confidence, 2)
    }

# ---------------- HERO PAGE ----------------
@app.get("/", response_class=HTMLResponse)
def hero(request: Request):
    return templates.TemplateResponse("hero.html", {"request": request})

# ---------------- REGISTER ----------------
@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/register", response_class=HTMLResponse)
def register_page_post(
    request: Request,
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...)
):
    # Check if username exists
    if users_collection.find_one({"username": username}):
        return templates.TemplateResponse(
            "register.html",
            {
                "request": request,
                "error": "Username already taken. Please choose another."
            }
        )

    # Check if email exists
    if users_collection.find_one({"email": email}):
        return templates.TemplateResponse(
            "register.html",
            {
                "request": request,
                "error": "Email already registered. Try logging in."
            }
        )

    # Hash password and save user
    hashed = hash_password(password)
    result = users_collection.insert_one({
        "username": username,
        "email": email,
        "password": hashed,
        "created_at": datetime.utcnow()
    })

    # Redirect to login page after successful registration
    return RedirectResponse("/login?registered=true", status_code=303)

# ---------------- LOGIN ----------------
@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, registered: Optional[str] = None):
    message = None
    if registered:
        message = "Registration successful! Please login."
    return templates.TemplateResponse(
        "login.html", 
        {
            "request": request,
            "message": message
        }
    )

@app.post("/login", response_class=HTMLResponse)
def login_post(
    request: Request, 
    email: str = Form(...), 
    password: str = Form(...)
):
    user = users_collection.find_one({"email": email})

    if not user or not verify_password(password, user["password"]):
        return templates.TemplateResponse(
            "login.html",
            {
                "request": request,
                "error": "Incorrect email or password. Please try again."
            }
        )

    # Create session
    token = create_session(str(user["_id"]), user["username"])
    
    # Redirect to dashboard with session cookie
    response = RedirectResponse("/dashboard", status_code=303)
    response.set_cookie(
        key="session_token",
        value=token,
        max_age=7*24*60*60,  # 7 days
        httponly=True,
        secure=False,  # Set to True in production with HTTPS
        samesite="lax"
    )
    return response

# ---------------- DASHBOARD ----------------
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    # Check if user is logged in
    session = get_user_from_token(session_token)
    if not session:
        return RedirectResponse("/login", status_code=303)
    
    return templates.TemplateResponse(
        "dashboard.html", 
        {
            "request": request, 
            "username": session["username"]
        }
    )

@app.post("/predict", response_class=HTMLResponse)
def predict(
    request: Request,
    comment: str = Form(...),
    session_token: Optional[str] = Cookie(None)
):
    # Check if user is logged in
    session = get_user_from_token(session_token)
    if not session:
        return RedirectResponse("/login", status_code=303)
    
    # Analyze comment
    analysis = analyze_comment(comment)
    
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "username": session["username"],
            "result": analysis["category"],
            "confidence": analysis["confidence"],
            "comment": comment
        }
    )

# ---------------- FORGOT PASSWORD ----------------
@app.get("/forgot-password", response_class=HTMLResponse)
def forgot_password_page(request: Request):
    return templates.TemplateResponse("forgot_password.html", {"request": request})

@app.post("/forgot-password")
def forgot_password_post(request: Request, email: str = Form(...)):
    # Check if email exists
    user = users_collection.find_one({"email": email})
    
    if user:
        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        expires_at = datetime.utcnow() + timedelta(hours=1)
        
        # Save reset token
        password_resets_collection.insert_one({
            "email": email,
            "token": reset_token,
            "expires_at": expires_at,
            "used": False
        })
        
        # Send email
        email_sent = send_password_reset_email(email, reset_token)
        
        if email_sent:
            return templates.TemplateResponse(
                "forgot_password.html",
                {
                    "request": request,
                    "success": "Password reset link has been sent to your email!"
                }
            )
        else:
            return templates.TemplateResponse(
                "forgot_password.html",
                {
                    "request": request,
                    "error": "Failed to send email. Please try again."
                }
            )
    else:
        # Don't reveal if email exists or not (security)
        return templates.TemplateResponse(
            "forgot_password.html",
            {
                "request": request,
                "success": "If this email exists, a reset link has been sent."
            }
        )

@app.get("/reset-password", response_class=HTMLResponse)
def reset_password_page(request: Request, token: str):
    # Verify token
    reset_request = password_resets_collection.find_one({
        "token": token,
        "expires_at": {"$gt": datetime.utcnow()},
        "used": False
    })
    
    if not reset_request:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "error": "Invalid or expired reset link."
            }
        )
    
    return templates.TemplateResponse(
        "reset_password.html",
        {
            "request": request,
            "token": token
        }
    )

@app.post("/reset-password")
def reset_password_post(
    request: Request,
    token: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...)
):
    # Check if passwords match
    if new_password != confirm_password:
        return templates.TemplateResponse(
            "reset_password.html",
            {
                "request": request,
                "token": token,
                "error": "Passwords do not match."
            }
        )
    
    # Verify token
    reset_request = password_resets_collection.find_one({
        "token": token,
        "expires_at": {"$gt": datetime.utcnow()},
        "used": False
    })
    
    if not reset_request:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "error": "Invalid or expired reset link."
            }
        )
    
    # Update password
    hashed = hash_password(new_password)
    users_collection.update_one(
        {"email": reset_request["email"]},
        {"$set": {"password": hashed}}
    )
    
    # Mark token as used
    password_resets_collection.update_one(
        {"token": token},
        {"$set": {"used": True}}
    )
    
    return RedirectResponse("/login?reset=true", status_code=303)

# ---------------- LOGOUT ----------------
@app.get("/logout")
def logout(session_token: Optional[str] = Cookie(None)):
    if session_token:
        delete_session(session_token)
    
    response = RedirectResponse("/", status_code=303)
    response.delete_cookie("session_token")
    return response