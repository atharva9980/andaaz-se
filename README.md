<div align="center">

# Andaaz Se — अंदाज़ से

### Preserve the recipe. Pass on the instinct.

**An evidence-grounded, multimodal cooking assistant that turns family recipe videos into interactive cooking journeys.**

![AWS](https://img.shields.io/badge/AWS-S3%20%7C%20DynamoDB%20%7C%20Transcribe-FF9900?style=flat-square&logo=amazonwebservices&logoColor=white)
![Python](https://img.shields.io/badge/Python-FastAPI-3776AB?style=flat-square&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-TypeScript-149ECA?style=flat-square&logo=react&logoColor=white)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=flat-square&logo=opencv&logoColor=white)

**Built for Winter Hacks 2026 · WeMakeDevs × AWS Builder Center**

[The problem](#the-problem) · [How it works](#how-it-works) · [AWS architecture](#architecture) · [Run locally](#run-locally)

<!-- Add the public or unlisted YouTube demo link here before submitting. -->

</div>

---

## The problem

> “थोड़ा सा घी डालो… सुनहरा होने तक भून लो… अंदाज़ से।”  
> *Add a little ghee. Sauté until golden. Use your instinct.*

For generations, family recipes have been passed down through observation, conversation and intuition — not precise measurements. That knowledge is particularly meaningful during winter, when dishes like gajar ka halwa, laddoos and seasonal snacks bring families together.

But when a student lives away from home, a beginner tries to recreate a childhood dish, or a family member is no longer available to teach them, instructions such as **“until golden”**, **“a little”**, and **“until it looks right”** become difficult to interpret.

A recording preserves the procedure, but it does not necessarily teach the instinct behind it. A conventional recipe generator may fill missing details with plausible but unsupported guesses.

**Andaaz Se bridges that gap: it preserves what a family actually said and showed, then helps the next generation recreate it.**

## The solution

Andaaz Se converts an ordinary cooking video into a structured, evidence-linked recipe. It combines timestamped speech, sampled video frames and multimodal reasoning to recover cooking instructions and target visual states. When quantities or instructions are uncertain, it asks the original recipe creator to clarify them instead of presenting every AI inference as fact.

During cooking, users can revisit the exact section of the original video and submit a photograph of their progress for comparison with the recipe's reference frame.

This is not just another recipe generator. It is an attempt to **transfer practical cooking knowledge across generations**.

## What makes Andaaz Se different?

| Conventional recipe experience | Andaaz Se |
| --- | --- |
| Static text instructions | Interactive, evidence-linked cooking steps |
| Approximate verbal cues without context | Visual target states linked to original video frames |
| AI-generated quantities may be mistaken for facts | Human clarification and explicit uncertainty |
| Watch an entire video to find a specific instruction | Timestamp-linked playback for each step |
| Beginners must judge progress themselves | Photo-based visual comparison and actionable feedback |

## How it works

### 1. Creator Studio — preserve family knowledge

1. Upload an MP4 recording of a family member preparing a dish.
2. Store the original video securely in Amazon S3.
3. Generate timestamped speech using Amazon Transcribe.
4. Extract representative frames and analyze visual cooking events in chronological windows.
5. Combine spoken instructions and visual observations into a recipe draft.
6. Review ingredients, instructions and clarification questions.
7. Confirm details and publish the recipe for others to follow.

### 2. Guided Cooking — recreate the tradition

1. Discover a published recipe.
2. Review ingredients and mark them as ready.
3. Follow the cooking instructions one step at a time.
4. Play the relevant timestamp in the original video.
5. View the expected visual state and its reference image.
6. Submit a photo of current cooking progress for AI-assisted visual comparison.

## Core technical innovations

### Multimodal temporal alignment

Speech and visual evidence answer different questions. Speech explains what the cook intends to do; frames show what actually appears in the recording. Andaaz Se processes timestamped transcript segments and extracted frames, then maps cooking events into an ordered timeline. Generated instructions retain links to source events, timestamps and applicable reference frames.

This gives a learner a way to inspect the original evidence behind a recommendation instead of receiving an isolated AI-generated sentence.

### Human-in-the-loop recipe generation

Family cooking often relies on approximate measurements. The recipe generation pipeline surfaces ambiguous details as clarification questions and incorporates the creator's answers into the published recipe. AI-extracted or unanswered quantities should be treated as unverified rather than as confirmed family measurements.

### Visual cooking verification

The verification pipeline compares two images in the context of a particular cooking step:

- A reference frame stored in S3 and extracted from the original video.
- A photograph uploaded by the person following the recipe.

It returns observations, visible differences and a recommendation, with one of three statuses:

| Status | Meaning |
| --- | --- |
| `MATCH` | The submitted photo visually resembles the expected cooking state. |
| `ADJUST` | Meaningful visible differences are present; the assistant suggests a next action. |
| `UNCERTAIN` | The image does not provide enough evidence for a reliable comparison. |

The assistant evaluates visible appearance, not internal temperature, microbial safety or exact cooking completion. It is guidance, not a safety certification.

## Architecture

```mermaid
flowchart TD
    subgraph Client[React and TypeScript]
        Creator[Creator Studio]
        Cook[Recipe Library and Guided Cooking]
    end
    subgraph Backend[FastAPI orchestration]
        Upload[Upload and status APIs]
        Extract[OpenCV frame extraction]
        Align[Temporal alignment]
        Draft[Recipe generation and clarification]
        Verify[Visual cooking verification]
    end
    subgraph AWS[AWS cloud services]
        S3[(Amazon S3 - videos, frames and JSON)]
        DB[(Amazon DynamoDB - recipe metadata)]
        Speech[Amazon Transcribe]
    end
    Model[Multimodal AI provider adapter]

    Creator --> Upload
    Upload --> S3
    Upload --> DB
    S3 --> Speech
    Speech --> Align
    S3 --> Extract
    Extract --> Model
    Model --> Align
    Align --> Draft
    Draft --> Model
    Draft --> S3
    Draft --> DB
    Cook --> DB
    Cook --> S3
    Cook --> Verify
    S3 --> Verify
    Verify --> Model
    Verify --> Cook
```

### Why AWS is central to Andaaz Se

| AWS service | Role in the working MVP |
| --- | --- |
| **Amazon S3** | Stores original videos, timestamped visual evidence, transcripts, analysis artifacts, drafts and published recipe JSON. Presigned URLs expose media for permitted viewing without requiring a public media bucket. |
| **Amazon Transcribe** | Transforms spoken instructions into timestamped text that can be aligned with cooking imagery. |
| **Amazon DynamoDB** | Maintains recipe identifiers, processing state and references to stored artifacts. Enables the published recipe library and resumable processing. |
| **Amazon Bedrock** | Integration path for Amazon Nova through the provider adapter. Bedrock invocation was blocked in the development account; the working demo uses Gemini for multimodal inference. |

The application uses a provider abstraction for multimodal reasoning, so the recipe-generation and verification pipelines do not need to be redesigned when switching inference providers. AWS remains responsible for the cloud data and speech-processing backbone of the working application.

## Technology stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Vite, CSS |
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Computer vision | OpenCV, NumPy |
| Cloud integration | Boto3, Amazon S3, Amazon DynamoDB, Amazon Transcribe |
| Multimodal inference | Gemini in the tested demo; Amazon Bedrock/Nova integration path |
| Data exchange | JSON, REST APIs, multipart file uploads |

## Repository structure

```text
andaaz-se/
├── backend/
│   ├── app/
│   │   ├── config.py
│   │   ├── main.py
│   │   ├── pipelines/
│   │   │   ├── preprocessing.py
│   │   │   ├── frame_extraction.py
│   │   │   ├── visual_extraction.py
│   │   │   ├── temporal_alignment.py
│   │   │   ├── multimodal_pipeline.py
│   │   │   ├── recipe_generation.py
│   │   │   └── cooking_verification.py
│   │   ├── routes/recipes.py
│   │   ├── schemas/clarification.py
│   │   └── services/
│   │       ├── aws_service.py
│   │       ├── s3_service.py
│   │       ├── transcribe_service.py
│   │       └── bedrock_service.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── App.css
│   │   ├── index.css
│   │   ├── api.ts
│   │   └── main.tsx
│   └── package.json
└── README.md
```

## API reference

All recipe routes use the `/api/recipes` prefix.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/upload` | Upload video and start transcription |
| GET | `/{recipe_id}/status` | Retrieve processing status |
| GET | `/{recipe_id}/transcript` | Retrieve timestamped speech |
| POST | `/{recipe_id}/analyze` | Run multimodal analysis |
| POST | `/{recipe_id}/draft` | Generate recipe and clarification questions |
| POST | `/{recipe_id}/finalize` | Apply creator clarifications and publish |
| GET | `/` | List published recipes |
| GET | `/{recipe_id}/recipe` | Retrieve recipe and presigned media URLs |
| POST | `/{recipe_id}/steps/{step_id}/verify` | Compare consumer photo with reference frame |

## Run locally

### Prerequisites

- Python and a compatible version of Node.js.
- An AWS account with configured credentials or an appropriate IAM role.
- A private S3 bucket, a DynamoDB table with `recipe_id` as its string partition key, and access to Amazon Transcribe in the configured region.
- Credentials for the enabled multimodal inference provider.

Never commit credentials, `.env` files or private keys. Configure only the AWS permissions required for the resources used by the application.

### Backend (Windows PowerShell)

```powershell
git clone https://github.com/atharva9980/andaaz-se.git
cd andaaz-se/backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Configure your local backend `.env` to match the variables in `app/config.py` and the provider service modules. Set the configured region, S3 bucket, DynamoDB table and inference provider. The tested local setup uses an AWS CLI profile (`AWS_PROFILE`) and the Gemini provider configuration (`GEMINI_API_KEY`, `GEMINI_MODEL_ID`). Do not use the original team's credentials or resources.

```powershell
python -m uvicorn app.main:app --reload
```

API documentation: <http://localhost:8000/docs>

### Frontend (a second terminal)

```powershell
cd frontend
npm install
```

Create `frontend/.env`:

```env
VITE_API_BASE_URL=http://localhost:8000
```

```powershell
npm run dev
```

Open <http://localhost:5173>. For a production frontend build, run `npm run build`.

## Validation and current MVP scope

The development tests successfully exercised recipe upload, transcription, multimodal analysis, recipe draft and finalization, published recipe retrieval and the visual verification endpoint. The React interface connects those APIs into creator and consumer workflows. These are functional integration checks, not a measured accuracy benchmark or a claim that every visual prediction is correct.

The MVP intentionally supports a focused workflow. It does not yet provide a production authentication and authorization system, a full model evaluation benchmark, automated long-running job orchestration, or guaranteed interpretation of every ambiguous recipe. The visual assistant cannot establish food safety from a photograph. Public hosting would require access controls, usage limits, secure transport and operational monitoring.

## Winter impact and future potential

Andaaz Se is designed for students living away from home, first-time cooks, families preserving seasonal food traditions, and anyone who wants to learn a loved one's cooking technique rather than simply read a list of ingredients.

In winter, the application can help families document the recipes they make together and share those experiences with loved ones who cannot be present. Its broader potential extends beyond a single season: a family-owned, searchable collection of culinary knowledge that survives the limitations of memory and geography.

The next engineering priorities are authentication and private family collections, stronger multilingual support, robust background processing, visual quality evaluation with consented data, and accessibility improvements.

## Acknowledgements

- Built during Winter Hacks 2026, organized by WeMakeDevs in collaboration with AWS Builder Center.
- ChatGPT was used as an AI coding and development assistant.
- Built using the open-source frameworks and packages listed in the project dependencies. Example media used in a public demo should be original or appropriately licensed and credited.

---

<div align="center">

**Some things cannot be measured in tablespoons. They are passed down through experience.**

*With Andaaz Se, that experience can travel a little further.*

</div>
