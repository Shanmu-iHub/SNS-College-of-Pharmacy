# SNS College of Pharmacy

Official website for **SNS College of Pharmacy**, Coimbatore.

## How to Run Locally

This is a static HTML/CSS/JS site. You can serve it locally using any static file server from the project root (`e:\website\SNS-College-of-Pharmacy`):

### Option 1: Python Dev Server (Recommended — supports OTP `POST` endpoints)

```powershell
python server.py
```

Then open [http://localhost:8000](http://localhost:8000) in your browser.
*(Note: `python -m http.server` does not support `POST` requests and will return `501 Unsupported method ('POST')` for `/api/send-otp.php`.)*

### Option 2: Node.js (`serve`)

```powershell
npx serve .
```

Then open the URL shown in the terminal (usually [http://localhost:3000](http://localhost:3000)).

### Option 3: VS Code Live Server

1. Open the project folder in VS Code.
2. Right-click `index.html` and select **Open with Live Server**.

## Notes

- **Admission Enquiry Popup & WhatsApp OTP**: `index.html` opens the admission enquiry popup on page load with the Bitrix24 CRM form and WhatsApp OTP validation. The OTP endpoints (`/api/send-otp.php`, `/api/verify-otp.php`, and `/api/send-confirmation.php`) require a PHP-enabled server environment to function.
