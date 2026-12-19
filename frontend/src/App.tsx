import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";

import {
  uploadRecipe,
  getStatus,
  analyzeRecipe,
  generateDraft,
  finalizeRecipe,
  listRecipes,
  getRecipe,
  verifyStep,
} from "./api";

import type {
  Recipe,
  RecipeSummary,
  Step,
  Ingredient,
  Verification,
} from "./api";

import "./App.css";

const stages = [
  "Uploading video to AWS",
  "Transcribing original instructions",
  "Analyzing visual cooking states",
  "Generating structured recipe",
  "Ready for your review",
];

const sleep = (ms: number) =>
  new Promise<void>((resolve) =>
    setTimeout(resolve, ms)
  );

function errorMessage(error: unknown) {
  return error instanceof Error
    ? error.message
    : "Something went wrong";
}

function formatTime(seconds = 0) {
  const minutes = Math.floor(seconds / 60);
  const remaining = Math.floor(seconds % 60);

  return `${minutes}:${String(remaining).padStart(2, "0")}`;
}

function quantityText(ingredient: Ingredient) {

  const quantity = ingredient.quantity;

  if (quantity === null || quantity === undefined) {
    return "Quantity not confirmed";
  }

  if (typeof quantity === "object") {

    const value =
      quantity.value ??
      quantity.amount ??
      quantity.quantity;

    const unit = quantity.unit ?? "";

    if (
      typeof value === "string" ||
      typeof value === "number"
    ) {
      return `${value} ${String(unit)}`.trim();
    }

    return "Quantity not confirmed";
  }

  return `${quantity} ${ingredient.unit || ""}`.trim();
}


// =====================================================
// INGREDIENT LIST
// =====================================================

function Ingredients({
  ingredients = [],
}: {
  ingredients?: Ingredient[];
}) {

  const [checked, setChecked] = useState<number[]>([]);

  return (
    <section className="panel">
      <div className="panel-heading">
        <h2>Ingredients</h2>
        <span className="tag">
          {checked.length}/{ingredients.length} ready
        </span>
      </div>

      {ingredients.length === 0 && (
        <p>No ingredients available.</p>
      )}

      <div className="ingredient-list">

        {ingredients.map((ingredient, index) => (

          <label
            className={`ingredient ${
              checked.includes(index) ? "checked" : ""
            }`}
            key={index}
          >

            <input
              type="checkbox"
              checked={checked.includes(index)}
              onChange={() =>
                setChecked((previous) =>
                  previous.includes(index)
                    ? previous.filter((i) => i !== index)
                    : [...previous, index]
                )
              }
            />

            <div className="ingredient-name">
              <strong>{ingredient.name}</strong>

              {ingredient.quantity_source ===
                "ai_extracted_unverified" && (
                <small>AI-extracted · not confirmed</small>
              )}
            </div>

            <span>{quantityText(ingredient)}</span>

          </label>
        ))}

      </div>
    </section>
  );
}


// =====================================================
// CREATOR STUDIO
// =====================================================

function Creator({
  onPublished,
}: {
  onPublished: (id: string) => void;
}) {

  const [title, setTitle] = useState("");
  const [video, setVideo] = useState<File | null>(null);

  const [recipeId, setRecipeId] = useState(
    () => localStorage.getItem("andaaz-last-recipe") || ""
  );

  const [resumeId, setResumeId] = useState(recipeId);

  const [stage, setStage] = useState(-1);
  const [busy, setBusy] = useState(false);

  const [error, setError] = useState("");
  const [draft, setDraft] = useState<Recipe | null>(null);

  const [answers, setAnswers] = useState<
    Record<string, string>
  >({});

  async function processRecipe(id: string) {

    setStage(1);

    let transcribed = false;

    for (let attempt = 0; attempt < 240; attempt++) {

      const status = await getStatus(id);

      if (status.status === "FAILED") {
        throw new Error(
          status.error || "Transcription failed"
        );
      }

      if (status.status === "TRANSCRIBED") {
        transcribed = true;
        break;
      }

      await sleep(3000);
    }

    if (!transcribed) {
      throw new Error(
        "Transcription is still processing. Resume this recipe shortly."
      );
    }

    setStage(2);

    await analyzeRecipe(id);

    setStage(3);

    const result = await generateDraft(id);

    setDraft(result);
    setAnswers({});
    setStage(4);
  }

  async function handleUpload(event: FormEvent) {

    event.preventDefault();

    if (!video || !title.trim()) return;

    setBusy(true);
    setError("");
    setDraft(null);
    setStage(0);

    try {

      const response = await uploadRecipe(
        video,
        title.trim()
      );

      const id = response.recipe_id;

      setRecipeId(id);
      setResumeId(id);

      localStorage.setItem("andaaz-last-recipe", id);

      await processRecipe(id);

    } catch (error) {

      setError(errorMessage(error));

    } finally {

      setBusy(false);
    }
  }

  async function resumeRecipe() {

    if (!resumeId.trim()) return;

    setBusy(true);
    setError("");
    setDraft(null);

    const id = resumeId.trim();

    setRecipeId(id);

    try {

      await processRecipe(id);

      localStorage.setItem("andaaz-last-recipe", id);

    } catch (error) {

      setError(errorMessage(error));

    } finally {

      setBusy(false);
    }
  }

  async function publish() {

    if (!recipeId || !draft) return;

    setBusy(true);
    setError("");

    try {

      await finalizeRecipe(recipeId, answers);

      onPublished(recipeId);

    } catch (error) {

      setError(errorMessage(error));

    } finally {

      setBusy(false);
    }
  }

  return (

    <main className="page">

      <div className="page-title">
        <div className="eyebrow">PRESERVE YOUR FAMILY RECIPES</div>
        <h1>Creator Studio</h1>
        <p>
          Turn traditional cooking videos into guided,
          interactive recipes.
        </p>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="creator-grid">

        <section className="panel">

          <h2>Add a family recipe</h2>

          <form onSubmit={handleUpload}>

            <label className="field-label">
              Recipe name
            </label>

            <input
              className="field"
              value={title}
              placeholder="Grandma's Gajar Ka Halwa"
              onChange={(event) =>
                setTitle(event.target.value)
              }
              required
              disabled={busy}
            />

            <label className="upload-zone">

              <span className="upload-icon">↑</span>

              <strong>
                {video
                  ? video.name
                  : "Choose a cooking video"}
              </strong>

              <small>MP4 · Up to 100 MB</small>

              <input
                type="file"
                accept="video/mp4,.mp4"
                disabled={busy}
                onChange={(event) =>
                  setVideo(event.target.files?.[0] || null)
                }
              />

            </label>

            <button
              className="primary full"
              disabled={busy || !video || !title.trim()}
            >
              {busy
                ? "Processing..."
                : "Generate my recipe"}
            </button>

          </form>

          <div className="resume-section">

            <h3>Resume an existing recipe</h3>

            <input
              className="field"
              placeholder="Recipe ID"
              value={resumeId}
              disabled={busy}
              onChange={(event) =>
                setResumeId(event.target.value)
              }
            />

            <button
              className="secondary full"
              disabled={busy || !resumeId.trim()}
              onClick={resumeRecipe}
            >
              Resume processing
            </button>

          </div>

        </section>

        <section className="panel">

          <div className="panel-heading">
            <h2>Processing pipeline</h2>
            {busy && <span className="tag">In progress</span>}
          </div>

          <div className="progress-track">

            <div
              className="progress-fill"
              style={{
                width: `${Math.max(
                  0,
                  stage === 4 ? 100 : stage * 25
                )}%`,
              }}
            />

          </div>

          <div className="timeline">

            {stages.map((name, index) => (

              <div className="timeline-row" key={name}>

                <span
                  className={`timeline-icon ${
                    index < stage || stage === 4
                      ? "done"
                      : index === stage && busy
                      ? "running"
                      : ""
                  }`}
                >
                  {index < stage || stage === 4
                    ? "✓"
                    : index + 1}
                </span>

                <div>
                  <strong>{name}</strong>

                  <small>
                    {index < stage || stage === 4
                      ? "Completed"
                      : index === stage && busy
                      ? "In progress"
                      : "Waiting"}
                  </small>
                </div>

              </div>
            ))}

          </div>

          {recipeId && (
            <small className="recipe-id">
              Recipe ID: {recipeId}
            </small>
          )}

        </section>

      </div>

      {draft && (

        <section className="review-section">

          <div className="page-title">
            <span className="tag">AI-GENERATED DRAFT</span>
            <h1>{draft.title}</h1>
            <p>{draft.description}</p>
          </div>

          <Ingredients
            key={draft.recipe_id}
            ingredients={draft.ingredients}
          />

          <section className="panel">

            <h2>Cooking instructions</h2>

            {draft.steps?.map((step, index) => (

              <div
                className="draft-step"
                key={step.step_id ?? index}
              >

                <span className="step-number">
                  {index + 1}
                </span>

                <div>

                  <strong>{step.instruction}</strong>

                  <p>{step.target_state}</p>

                  <small>
                    Video evidence: {formatTime(step.start_time)}
                  </small>

                </div>

              </div>
            ))}

          </section>

          <section className="panel">

            <h2>Let's clarify the little details</h2>

            <p>
              Confirm uncertain quantities and instructions
              using your family's original cooking knowledge.
            </p>

            {(draft.questions || []).map((question) => (

              <div
                className="question"
                key={question.question_id}
              >

                <label className="field-label">
                  {question.question}
                </label>

                <input
                  className="field"
                  placeholder="Enter the correct detail"
                  value={answers[question.question_id] || ""}
                  disabled={busy}
                  onChange={(event) =>
                    setAnswers((previous) => ({
                      ...previous,
                      [question.question_id]:
                        event.target.value,
                    }))
                  }
                />

              </div>
            ))}

            {!draft.questions?.length && (
              <p>No clarification questions were generated.</p>
            )}

            <small>
              Unanswered details may remain unconfirmed.
            </small>

            <button
              className="primary full"
              disabled={busy}
              onClick={publish}
            >
              {busy ? "Publishing..." : "Publish family recipe"}
            </button>

          </section>

        </section>
      )}

    </main>
  );
}


// =====================================================
// VISUAL COOKING VERIFICATION
// =====================================================

function VisualVerification({
  recipeId,
  step,
}: {
  recipeId: string;
  step: Step;
}) {

  const [image, setImage] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [result, setResult] = useState<Verification | null>(null);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {

    if (!image) {
      setPreview("");
      return;
    }

    const url = URL.createObjectURL(image);

    setPreview(url);

    return () => URL.revokeObjectURL(url);

  }, [image]);

  async function verify() {

    if (!image) return;

    setBusy(true);
    setError("");
    setResult(null);

    try {

      const response = await verifyStep(
        recipeId,
        step.step_id,
        image
      );

      setResult(response);

    } catch (error) {

      setError(errorMessage(error));

    } finally {

      setBusy(false);
    }
  }

  return (

    <section className="panel verification-panel">

      <div className="panel-heading">
        <h2>Visual cooking assistant</h2>
        <span className="tag">Multimodal AI</span>
      </div>

      <p>
        Compare your cooking progress with the original
        recipe's visual evidence.
      </p>

      {step.reference_frame?.image_url ? (

        <>

          <div className="comparison">

            <div>

              <small>Original recipe</small>

              <img
                src={step.reference_frame.image_url}
                alt="Original cooking reference"
              />

            </div>

            <div>

              <small>Your cooking</small>

              <label className="image-upload">

                {preview ? (

                  <img
                    src={preview}
                    alt="Your cooking progress"
                  />

                ) : (

                  <div>
                    <span>+</span>
                    <strong>Add a photo</strong>
                  </div>

                )}

                <input
                  type="file"
                  accept="image/jpeg,image/png"
                  disabled={busy}
                  onChange={(event) => {

                    const file =
                      event.target.files?.[0] || null;

                    if (file && file.size > 8 * 1024 * 1024) {

                      setError("Image must be under 8 MB");
                      return;

                    }

                    setImage(file);
                    setResult(null);
                    setError("");
                  }}
                />

              </label>

            </div>

          </div>

          <button
            className="primary full"
            disabled={!image || busy}
            onClick={verify}
          >
            {busy
              ? "Analyzing cooking progress..."
              : "Check my cooking"}
          </button>

        </>

      ) : (

        <p>No reference image is available for this step.</p>

      )}

      {error && <div className="error">{error}</div>}

      {result && (

        <div
          className={
            `verification-result ${
              result.verification.status.toLowerCase()
            }`
          }
        >

          <h3>

            {result.verification.status === "MATCH"
              ? "✓ Visually matches the recipe"
              : result.verification.status === "ADJUST"
              ? "Adjustment recommended"
              : "More visual evidence needed"}

          </h3>

          <p>{result.verification.observation}</p>

          <ul>

            {result.verification.differences?.map(
              (difference, index) => (

                <li key={index}>{difference}</li>

              )
            )}

          </ul>

          <strong>What to do next</strong>

          <p>{result.verification.recommendation}</p>

        </div>

      )}

      <small className="disclaimer">
        Visual guidance only. Photos cannot confirm
        food safety or internal doneness.
      </small>

    </section>
  );
}


// =====================================================
// GUIDED COOKING EXPERIENCE
// =====================================================

function CookingMode({
  recipe,
  onBack,
}: {
  recipe: Recipe;
  onBack: () => void;
}) {

  const steps = recipe.steps || [];

  const [current, setCurrent] = useState(0);
  const [finished, setFinished] = useState(false);

  const videoRef = useRef<HTMLVideoElement>(null);

  const step = steps[current];

  function seekVideo(time = 0) {

    const player = videoRef.current;

    if (!player) return;

    player.currentTime = Math.max(0, time);

    void player.play().catch(() => {});
  }

  if (!step) {

    return (
      <main className="page">
        <button className="secondary" onClick={onBack}>
          ← Back
        </button>
        <p>No cooking instructions available.</p>
      </main>
    );
  }

  return (

    <main className="page">

      <button className="text-button" onClick={onBack}>
        ← All family recipes
      </button>

      <div className="page-title">

        <div className="eyebrow">YOUR GUIDED COOKING EXPERIENCE</div>

        <h1>{recipe.title}</h1>

        <p>{recipe.description}</p>

      </div>

      <Ingredients ingredients={recipe.ingredients} />

      <div className="cooking-grid">

        <section className="panel">

          <div className="panel-heading">

            <h2>Original family video</h2>

            <span className="tag">
              {formatTime(step.start_time)}
            </span>

          </div>

          {recipe.video_url && (

            <video
              ref={videoRef}
              className="recipe-video"
              src={recipe.video_url}
              controls
              playsInline
              preload="metadata"
            />

          )}

          <button
            className="secondary full"
            onClick={() => seekVideo(step.start_time)}
            disabled={!recipe.video_url}
          >
            ▶ Watch this cooking step
          </button>

          <div className="step-navigation">

            {steps.map((item, index) => (

              <button
                key={item.step_id}
                className={`step-pill ${
                  index === current ? "active" : ""
                }`}
                onClick={() => {
                  setCurrent(index);
                  setFinished(false);
                }}
              >
                {index + 1}
              </button>

            ))}

          </div>

        </section>

        <section className="panel current-step">

          <span className="tag">
            STEP {current + 1} OF {steps.length}
          </span>

          <h2>{step.instruction}</h2>

          {step.target_state && (

            <div className="target-state">

              <small>EXPECTED COOKING STATE</small>

              <strong>{step.target_state}</strong>

            </div>

          )}

          {!!step.original_instructions?.length && (

            <div className="original-voice">

              <small>FROM THE ORIGINAL RECIPE</small>

              {step.original_instructions.map(
                (instruction, index) => (

                  <p key={index}>{instruction}</p>

                )
              )}

            </div>

          )}

          <div className="navigation-buttons">

            <button
              className="secondary"
              disabled={current === 0}
              onClick={() => {

                setFinished(false);
                setCurrent(current - 1);

              }}
            >
              ← Previous
            </button>

            <button
              className="primary"
              onClick={() => {

                if (current === steps.length - 1) {

                  setFinished(true);

                } else {

                  setCurrent(current + 1);

                }

              }}
            >
              {current === steps.length - 1
                ? "Finish recipe"
                : "Next step →"}
            </button>

          </div>

          {finished && (

            <div className="success">
              You've reached the end of the family recipe!
            </div>

          )}

        </section>

      </div>

      <VisualVerification
        key={`${recipe.recipe_id}-${step.step_id}`}
        recipeId={recipe.recipe_id}
        step={step}
      />

    </main>
  );
}


// =====================================================
// RECIPE LIBRARY
// =====================================================

function Library({
  revision,
  openRecipe,
}: {
  revision: number;
  openRecipe: (id: string) => void;
}) {

  const [recipes, setRecipes] = useState<RecipeSummary[]>([]);
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {

    let cancelled = false;

    setBusy(true);
    setError("");

    listRecipes()

      .then((response) => {

        if (!cancelled) setRecipes(response.recipes);

      })

      .catch((error) => {

        if (!cancelled) setError(errorMessage(error));

      })

      .finally(() => {

        if (!cancelled) setBusy(false);

      });

    return () => {

      cancelled = true;

    };

  }, [revision]);

  const filtered = recipes.filter((recipe) =>
    recipe.title.toLowerCase().includes(
      search.toLowerCase()
    )
  );

  return (

    <main className="page">

      <div className="hero">

        <div className="eyebrow">
          FROM ONE GENERATION TO THE NEXT
        </div>

        <h1>Cook with memories.<br />Cook Andaaz Se.</h1>

        <p>
          Discover family recipes that preserve the
          little details behind every winter tradition.
        </p>

        <input
          className="search"
          placeholder="Search family recipes..."
          value={search}
          onChange={(event) =>
            setSearch(event.target.value)
          }
        />

      </div>

      <div className="panel-heading">

        <h2>Family recipe collection</h2>

        <span className="tag">
          {filtered.length} recipes
        </span>

      </div>

      {error && <div className="error">{error}</div>}

      {busy && <p>Loading family recipes...</p>}

      {!busy && !error && filtered.length === 0 && (

        <section className="panel">

          <h3>No recipes found</h3>

          <p>
            Publish a recipe using Creator Studio,
            or try a different search.
          </p>

        </section>

      )}

      <div className="recipe-grid">

        {filtered.map((recipe) => (

          <article
            className="recipe-card"
            key={recipe.recipe_id}
          >

            <div className="recipe-cover">
              <span>अंदाज़ से</span>
            </div>

            <div className="recipe-card-content">

              <span className="tag">
                Family recipe
              </span>

              <h2>{recipe.title}</h2>

              <p>Step-by-step guided cooking</p>

              <button
                className="primary full"
                onClick={() =>
                  openRecipe(recipe.recipe_id)
                }
              >
                Start cooking →
              </button>

            </div>

          </article>
        ))}

      </div>

    </main>
  );
}


// =====================================================
// MAIN APPLICATION
// =====================================================

function App() {

  const [tab, setTab] = useState<"library" | "creator">(
    "library"
  );

  const [recipe, setRecipe] = useState<Recipe | null>(null);

  const [revision, setRevision] = useState(0);

  const [loadingRecipe, setLoadingRecipe] = useState(false);

  const [error, setError] = useState("");

  async function openRecipe(id: string) {

    setError("");
    setTab("library");
    setLoadingRecipe(true);

    try {

      const result = await getRecipe(id);

      setRecipe(result);

    } catch (error) {

      setError(errorMessage(error));

    } finally {

      setLoadingRecipe(false);

    }
  }

  function handlePublished(id: string) {

    setRevision((previous) => previous + 1);

    void openRecipe(id);
  }

  return (

    <>

      <header className="navbar">

        <button
          className="brand"
          onClick={() => {
            setTab("library");
            setRecipe(null);
          }}
        >

          <span className="brand-icon">अ</span>

          <div>
            <strong>Andaaz Se.</strong>
            <small>Recipes with roots.</small>
          </div>

        </button>

        <nav>

          <button
            className={tab === "library" ? "nav-active" : ""}
            onClick={() => {
              setTab("library");
              setRecipe(null);
            }}
          >
            Explore recipes
          </button>

          <button
            className={tab === "creator" ? "nav-active" : ""}
            onClick={() => setTab("creator")}
          >
            Creator Studio
          </button>

        </nav>

      </header>

      {error && <div className="global-error error">{error}</div>}

      <div hidden={tab !== "creator"}>

        <Creator onPublished={handlePublished} />

      </div>

      <div hidden={tab !== "library"}>

        {loadingRecipe ? (

          <main className="page">
            <div className="panel">
              Loading your family recipe...
            </div>
          </main>

        ) : recipe ? (

          <CookingMode
            key={recipe.recipe_id}
            recipe={recipe}
            onBack={() => {

              setRecipe(null);
              setRevision((previous) => previous + 1);

            }}
          />

        ) : (

          <Library
            revision={revision}
            openRecipe={openRecipe}
          />

        )}

      </div>

      <footer>
        Andaaz Se · Preserving the warmth of family traditions
      </footer>

    </>
  );
}

export default App;