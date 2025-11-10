#!/usr/bin/env python3
"""
Quick startup script for the Insider Threat Dashboard
"""

import subprocess
import sys
import os
import time
from pathlib import Path

def check_requirements():
    """Check if all requirements are met"""
    print("🔍 Checking requirements...")
    
    # Check if we're in the right directory
    if not Path("api/main.py").exists():
        print("❌ Please run this script from the project root directory")
        return False
    
    # Check if models exist
    if not Path("models/if_model.joblib").exists() or not Path("models/scaler.joblib").exists():
        print("❌ ML model files not found in models/ directory")
        return False
    
    # Check environment files
    if not Path(".env").exists():
        print("❌ Backend .env file not found")
        return False
    
    if not Path("frontend/.env").exists():
        print("❌ Frontend .env file not found")
        return False
    
    print("✅ All requirements met!")
    return True

def start_backend():
    """Start the backend server"""
    print("\n🚀 Starting backend server...")
    try:
        # Start backend in background
        backend_process = subprocess.Popen([
            sys.executable, "-m", "uvicorn", "api.main:app", 
            "--reload", "--host", "0.0.0.0", "--port", "8000"
        ])
        
        print("✅ Backend server starting on http://localhost:8000")
        print("📊 API Documentation: http://localhost:8000/docs")
        print("🔍 Health Check: http://localhost:8000/health")
        
        return backend_process
    except Exception as e:
        print(f"❌ Failed to start backend: {e}")
        return None

def start_frontend():
    """Start the frontend development server"""
    print("\n🎨 Starting frontend development server...")
    try:
        # Change to frontend directory and start
        frontend_process = subprocess.Popen([
            "npm", "run", "dev"
        ], cwd="frontend")
        
        print("✅ Frontend server starting on http://localhost:5173")
        
        return frontend_process
    except Exception as e:
        print(f"❌ Failed to start frontend: {e}")
        return None

def main():
    print("🚀 Insider Threat Dashboard - Quick Start")
    print("=" * 50)
    
    # Check requirements
    if not check_requirements():
        print("\n❌ Requirements not met. Please check the setup.")
        return
    
    print("\n📋 Configuration Summary:")
    print("✅ Environment files configured")
    print("✅ ML models available")
    print("✅ Admin email: shaikraiyan2005@gmail.com")
    print("✅ API URL: http://localhost:8000")
    print("✅ Frontend URL: http://localhost:5173")
    
    # Ask user what to start
    print("\n🎯 What would you like to start?")
    print("1. Backend only")
    print("2. Frontend only") 
    print("3. Both (recommended)")
    print("4. Exit")
    
    choice = input("\nEnter your choice (1-4): ").strip()
    
    backend_process = None
    frontend_process = None
    
    try:
        if choice == "1":
            backend_process = start_backend()
        elif choice == "2":
            frontend_process = start_frontend()
        elif choice == "3":
            backend_process = start_backend()
            if backend_process:
                time.sleep(3)  # Give backend time to start
                frontend_process = start_frontend()
        elif choice == "4":
            print("👋 Goodbye!")
            return
        else:
            print("❌ Invalid choice")
            return
        
        if backend_process or frontend_process:
            print("\n" + "=" * 50)
            print("🎉 Application started successfully!")
            print("\n📱 Access the application:")
            if frontend_process:
                print("   Frontend: http://localhost:5173")
            if backend_process:
                print("   Backend API: http://localhost:8000")
                print("   API Docs: http://localhost:8000/docs")
            
            print("\n⚠️  Important Notes:")
            print("   • Make sure you've set up Supabase database schema")
            print("   • Configure Clerk webhook endpoint if needed")
            print("   • Your admin email: shaikraiyan2005@gmail.com")
            
            print("\n🛑 Press Ctrl+C to stop the servers")
            
            # Wait for user to stop
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\n\n🛑 Stopping servers...")
                if backend_process:
                    backend_process.terminate()
                if frontend_process:
                    frontend_process.terminate()
                print("✅ Servers stopped")
    
    except Exception as e:
        print(f"\n❌ Error: {e}")
        if backend_process:
            backend_process.terminate()
        if frontend_process:
            frontend_process.terminate()

if __name__ == "__main__":
    main()