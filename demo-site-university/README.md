# University Admission Demo Site with GhostWorker SDK

This is a standalone demo site demonstrating the GhostWorker SDK integration for university admission workflows.

## What This Demonstrates

- **SDK Injection**: GhostWorker SDK loaded via script tag
- **Event Tracking**: Automatic DOM event observation (clicks, changes, file uploads)
- **Document Processing**: Upload Aadhaar, PAN, and 10th certificate documents
- **OCR Extraction**: Automatic text extraction from uploaded documents
- **Validation**: Deterministic validation of extracted data
- **Autofill**: Automatic form filling with validated data
- **Decision Engine**: Real-time AI decisions (wait/extract/validate/autofill/escalate)

## How to Run

1. **Start the GhostWorker Backend**:
   ```bash
   cd backend
   uvicorn main:app --reload --port 8000
   ```

2. **Open the Demo Site**:
   - Simply open `index.html` in a web browser
   - Or use a local server:
     ```bash
     # Using Python
     python -m http.server 8080
     
     # Using Node.js
     npx serve
     ```

3. **Access the Demo**:
   - Open `http://localhost:8080` (or your chosen port)
   - The SDK will initialize automatically on page load

## SDK Configuration

The SDK is initialized with these settings:
- **API Key**: `demo_client_key`
- **Company ID**: `demo_university`
- **Workflow Type**: `university_admission`
- **Backend URL**: `http://localhost:8000/api/v1`

## Form Fields

- Student name
- Date of birth
- Education board
- Passing year
- Total marks
- School name

## Document Upload

The demo accepts these document types:
- **Aadhaar Card**: PDF, PNG, JPEG
- **PAN Card**: PDF, PNG, JPEG
- **10th Certificate**: PDF, PNG, JPEG

## How It Works

1. **SDK Initialization**: On page load, SDK connects to backend and creates a session
2. **Event Observation**: SDK automatically tracks user interactions (clicks, form changes, file uploads)
3. **Document Upload**: When you upload a document, it's sent to the backend
4. **OCR Processing**: Backend extracts text and fields using PaddleOCR
5. **Validation**: Extracted data is validated using deterministic rules
6. **Autofill**: Validated data automatically fills the form fields
7. **Decision Display**: Real-time decisions shown in the "Invisible worker state" panel

## Status Panel

The status panel shows:
- **Completion**: Form completion percentage
- **Decision**: Current AI decision (wait/extract/validate/autofill/escalate)
- **Status Message**: Explanation of current state

## Event Stream

The event stream shows real-time SDK events:
- SDK initialization
- Document uploads
- OCR processing
- Validation results
- Autofill actions
- Error states

## Customization

To customize for your own integration:

1. **Change SDK Configuration** in `index.html`:
   ```javascript
   const session = await GhostWorker.init({
       apiKey: 'your_api_key',
       companyId: 'your_company_id',
       workflowType: 'your_workflow_type',
       backendURL: 'https://your-api.com/api/v1'
   });
   ```

2. **Modify Form Fields**: Update HTML form fields and add `data-ghostworker-field` attributes

3. **Adjust Document Types**: Modify the file input accept attributes and handling logic

## Troubleshooting

- **SDK Initialization Failed**: Ensure backend is running on port 8000
- **CORS Errors**: Check backend CORS settings in `main.py`
- **Document Upload Failed**: Verify file type and size limits in backend
- **OCR Not Working**: Ensure PaddleOCR is properly initialized in backend

## Architecture

This demo shows the SDK working as a standalone client:
- **No Framework Dependencies**: Pure HTML/JavaScript
- **Script Tag Injection**: SDK loaded via `<script>` tag
- **REST API Communication**: All communication via fetch to backend
- **Automatic Event Tracking**: DOM observers track user behavior
- **Decision Engine**: Backend analyzes context and returns actions

## Differences from KYC Demo

While both demos share the same SDK and backend, they demonstrate:
- **Different Workflow Types**: `university_admission` vs `hr_kyc_onboarding`
- **Different Company IDs**: `demo_university` vs `demo_kyc`
- **Different Form Fields**: Academic vs identity verification fields
- **Same SDK**: Reusable across different use cases

## Next Steps

- Integrate SDK into your own website
- Customize workflow types and decision logic
- Add additional document types
- Implement custom autofill mappings
- Set up production backend and CDN
