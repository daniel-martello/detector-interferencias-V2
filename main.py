from src.enacom.repository import google_drive

if __name__ == '__main__':
   google_drive.download_zip()
   google_drive.unzip()
   X, Y = google_drive.process_txts()
   google_drive.save_data(X, Y)

