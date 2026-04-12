```powershell
.\venv\Scripts\activate
python -m app.main
python app/main.py``
pip install -r requirements.txt


cd /mnt/d/Code/My_Project/Flutter/PBL5/server
source .venv/bin/activate
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121 --force-reinstall
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
