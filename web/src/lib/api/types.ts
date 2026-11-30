// Types for the Tacit backend API. Source of truth: docs/API.md (v1 contract).
// Times are seconds unless a field ends in `_ms`. Pixel coordinates are source-video pixels.

export type Vec2 = [number, number]
export type Vec3 = [number, number, number]
export type Box = [number, number, number, number]

export type Backend = 'tt' | 'cpu' | 'cache' | 'mock'

export interface ServedBy {
  model: string
  chip: number | null
  backend: Backend
  ms: number
}

export interface ApiErrorBody {
  error: {
    code: 'not_found' | 'bad_request' | 'model_unavailable' | 'internal' | string
    message: string
    detail?: Record<string, unknown>
  }
}

// System

/** `GET /api/health` (CONTRACT 1). Cheap: no model probes. */
export interface Health {
  ok: boolean
  version: string
  /** TACIT_HOME of the app that answered. */
  home?: string
  /** The data directory (TACIT_DATA, else `<home>/data`); proposed addition to CONTRACT 1. */
  data?: string
  recipe?: string
  pid?: number
}

export interface BoxModel {
  key?: string
  name: string
  role: string
  port: number
  healthy: boolean
  /** Health check timed out but it answered within the last 2 min: working, not down. */
  busy?: boolean
  p50_ms: number | null
  calls: number
  errors?: number
  backend: Backend
  // Optional extras the backend may add (cohost status per member).
  dram_gib?: number
  l1_kib?: number
  history_ms?: number[]
}

/** Who serves a model group (CONTRACT 2b): Tacit stops only what it started. */
export interface GroupServedBy {
  bundle: string
  container: string | null
  started_by_tacit: boolean
}

export interface BoxChip {
  id: number
  board: string
  group: string
  status: 'ok' | 'degraded' | 'down' | 'idle' | string
  models: BoxModel[]
  served_by?: GroupServedBy | null
  /** The exact `tt serve …` command for this group, rendered by the backend. */
  serve_command?: string | null
  memory?: {
    dram_gib: number
    dram_total_gib: number
    l1_used_kib?: number
    l1_total_kib?: number
    members?: Record<string, number>
    device_owner?: string | null
  }
}

/** One Tenstorrent device, from `tt device status --json` (CONTRACT 2b). Numbered from 0. */
export interface BoxDevice {
  index: number
  board_type: string
  temperature_c: number | null
  power_w: number | null
  aiclk_mhz: number | null
  voltage_v: number | null
  dram_status?: string | null
}

export interface HostStats {
  cpu_pct: number
  ram_pct: number
  ram_gb: number
}

export interface BoxStatus {
  /** The chip-1 voice gate: queued listen / interactive / batch requests. */
  speech_queue?: { listen: number; interactive: number; batch: number; busy: boolean }
  host: string
  /** CPU and RAM of the host (CONTRACT 2b, DECISIONS 16). */
  host_load?: HostStats | null
  devices?: BoxDevice[]
  updated_at: string
  chips: BoxChip[]
  totals: { models: number; healthy: number; chips: number }
  /** `tt model ps`, rendered by the backend; proposed addition to CONTRACT 2b. */
  ps_command?: string | null
}

export type Role = 'expert' | 'trainee' | 'manager' | 'buyer'

export interface User {
  id: string
  name: string
  role: Role
  title: string
  avatar: string
}

export interface Sample {
  id: string
  title: string
  video: string
  thumb: string
  duration: number
  kind: 'real' | 'ai-generated'
  /** Stock-footage credit, "Name (profile url)". */
  author?: string
  /** "License name (license url)", sometimes followed by a note. */
  license?: string
  /** The clip's page on the stock site. */
  source_url?: string
}

export interface SampleVerification {
  sample_id: string
  kind: Sample['kind']
  status: VerificationStatus
  score: number | null
  method: string
  details: Record<string, number>
  times?: number[]
  pointcloud: string | null
  points?: number
  served_by?: ServedBy[]
}

// Skills

export type SkillStatus = 'draft' | 'processing' | 'ready' | 'failed'
export type VerificationStatus = 'pending' | 'verified' | 'suspect'

export interface PersonRef {
  id: string
  name: string
  title?: string
}

export interface SkillSummary {
  id: string
  title: string
  summary: string
  status: SkillStatus
  created_at: string
  expert: PersonRef
  thumb: string | null
  duration: number | null
  steps_count: number
  verification_status: VerificationStatus
  listed: boolean
  /** live, upload or sample (the seeded demo skills come from samples). */
  source_kind?: string
}

export interface Consent {
  motion: boolean
  gaze: boolean
  voice_text: boolean
  raw_video: boolean
  signed_by?: string | null
  signed_at?: string | null
  /** CONTRACT 2b (the v1 keys above are mirrored): export of motion data needs `motion_data`. */
  motion_data?: boolean
  video?: boolean
  by?: string | null
  at?: string | null
}

export interface Step {
  id: string
  index: number
  t_start: number
  t_end: number
  title: string
  instruction: string
  why: string
  why_source: 'expert' | 'inferred'
  keyframe: string | null
  objects: string[]
  hand: 'left' | 'right' | 'both' | string | null
  gaze_target: string | null
  tips: string[]
}

export interface QA {
  id?: string
  step_id: string
  t: number
  question: string
  question_audio?: string | null
  answer: string | null
  answer_audio?: string | null
}

export interface QuizItem {
  q: string
  choices: string[]
  answer: number
  explain: string
}

export interface Verification {
  status: VerificationStatus
  score: number | null
  method: string
  /** Known keys: views, reproj_px or reproj_rel, depth_stability, camera_drift, static_pixels. */
  details: { views: number; reproj_px?: number; reproj_rel?: number; depth_stability?: number; camera_drift?: number; [k: string]: unknown }
  checked_at: string | null
  pointcloud: string | null
  served_by?: ServedBy[]
}

export interface RobotAction {
  op: 'pick' | 'place' | string
  object?: string
  target?: string
}

export interface PolicyInfo {
  status: 'untrained' | 'training' | 'trained' | 'failed'
  success_rate: number | null
  trials: number | null
  trained_at: string | null
}

export interface ModelUsage {
  model: string
  chip: number | null
  calls: number
  p50_ms: number | null
  backend: Backend
}

export interface Skill {
  id: string
  title: string
  summary: string
  status: SkillStatus
  created_at: string
  expert: PersonRef
  source: {
    kind: 'live' | 'upload' | 'sample'
    /** The sample clip a sample-based skill was made from (its credit lives on /api/samples). */
    sample_id?: string | null
    video: string | null
    fps: number
    duration: number
    width: number
    height: number
  }
  consent: Consent
  steps: Step[]
  qa: QA[]
  sop_markdown: string
  quiz: QuizItem[]
  safety: string[]
  verification: Verification
  robot: {
    program: RobotAction[]
    policy: PolicyInfo
    gr00t: { last_run: string | null }
  }
  listing_id: string | null
  models_used: ModelUsage[]
  job_id?: string | null
}

export interface HandFrame {
  side: 'left' | 'right'
  bbox: Box
  lm2d: Vec2[]
  world: Vec3[]
  cam_t: Vec3 | null
  score: number
  source: string
}

export interface PoseFrame {
  lm2d: [number, number, number][]
  world: Vec3[]
}

export interface GazeFrame {
  x: number
  y: number
  inout: number
  target: string | null
}

export interface ObjectDet {
  label: string
  score: number
  box: Box
}

export interface TrackFrame {
  t: number
  hands: HandFrame[]
  pose: PoseFrame | null
  head: { bbox: Box } | null
  gaze: GazeFrame | null
  objects: ObjectDet[]
}

export interface Tracks {
  fps: number
  width: number
  height: number
  frames: TrackFrame[]
}

export interface TwinFrame {
  t: number
  body: Vec3[] | null
  hands: { left: Vec3[] | null; right: Vec3[] | null }
  gaze: { origin: Vec3; target: Vec3 } | null
  objects: { label: string; pos: Vec3 }[]
}

export interface Twin {
  fps: number
  frames: TwinFrame[]
  bounds: { min: Vec3; max: Vec3 }
  up: Vec3
  /** The recording camera in the twin frame (pinhole intrinsics in source pixels). */
  camera?: { position: Vec3; f?: number; cx?: number; cy?: number; person_depth_m?: number }
}

// Jobs

export type JobStatus = 'queued' | 'running' | 'done' | 'failed'
export type StageStatus = 'pending' | 'queued' | 'running' | 'done' | 'failed' | 'skipped'

export interface JobStage {
  name: string
  status: StageStatus
  ms?: number | null
  progress?: number | null
  detail?: string | null
  models?: string[]
}

export interface Job<R = Record<string, unknown>> {
  id: string
  kind: 'process' | 'verify' | 'train' | 'evaluate' | string
  skill_id: string
  status: JobStatus
  progress: number
  stage: string | null
  stages: JobStage[]
  error: string | null
  result: R | null
}

export interface TrainResult {
  loss_curve: [number, number][]
  policy_path?: string
}

export interface EvalTrial {
  seed: number
  success: boolean
  steps: number
  reason: string | null
}

export interface EvalResult {
  success_rate: number
  trials: EvalTrial[]
}

// Live capture (WS /ws/capture/{skill_id})

export interface AnalysisMsg {
  type: 'analysis'
  t: number
  hands: HandFrame[]
  pose: PoseFrame | null
  head: { bbox: Box } | null
  gaze: GazeFrame | null
  objects: ObjectDet[]
  timing_ms: Record<string, number>
  served_by: ServedBy[]
  width?: number
  height?: number
}

export interface CaptureEventMsg {
  type: 'event'
  t: number
  kind: 'grasp' | 'release' | 'move' | 'look' | 'pause'
  hand?: string
  object?: string
}

export interface StepMsg {
  type: 'step'
  step: Partial<Step>
}

export interface CoachMsg {
  type: 'coach'
  id: string
  t: number
  text: string
  audio: string | null
  /** True when the voice is still being synthesised and follows as `coach_audio`. */
  pending_audio?: boolean
}

export interface CoachAudioMsg {
  type: 'coach_audio'
  id: string
  audio: string
  duration: number
}

export interface TranscriptMsg {
  type: 'transcript'
  question_id: string | null
  text: string
  ms: number
}

export interface SavedMsg {
  type: 'saved'
  skill_id: string
  job_id: string
}

export interface ErrorMsg {
  type: 'error'
  message: string
}

export type CaptureServerMsg =
  | AnalysisMsg
  | CaptureEventMsg
  | StepMsg
  | CoachMsg
  | CoachAudioMsg
  | TranscriptMsg
  | SavedMsg
  | ErrorMsg

export type CaptureClientMsg =
  | { type: 'frame'; t: number; jpeg: string }
  | { type: 'answer'; t: number; wav: string; question_id?: string }
  | { type: 'say'; text: string; question_id?: string }
  | { type: 'stop' }

// Speech

export interface TtsResponse {
  audio: string
  duration: number
  served_by: ServedBy[]
}

export interface SttResponse {
  text: string
  served_by: ServedBy[]
}

// Learn

export interface LessonSummary {
  skill_id: string
  title: string
  steps_count: number
  duration: number | null
  expert: PersonRef
  thumb: string | null
  progress: number | null
}

export interface LessonStep {
  index: number
  title: string
  instruction: string
  why: string
  keyframe: string | null
  t_start: number
  t_end: number
  narration_audio: string | null
}

export interface Lesson {
  skill_id: string
  title: string
  steps: LessonStep[]
  quiz: QuizItem[]
  intro_audio: string | null
}

export type LearnServerMsg =
  | (Omit<AnalysisMsg, 'type'> & { type: 'analysis' })
  | {
      type: 'feedback'
      step_index: number
      score: number
      phase: number
      hint: string | null
      done: boolean
    }
  | { type: 'step_done'; step_index: number; score: number }
  | ErrorMsg

export type LearnClientMsg =
  | { type: 'frame'; t: number; jpeg: string }
  | { type: 'step'; index: number }
  | { type: 'stop' }

export interface CompleteResult {
  score: number
  passed: boolean
  certificate: string | null
}

export interface ProgressRow {
  trainee: PersonRef & { title?: string; avatar?: string }
  skill_id: string
  skill_title?: string
  steps_done: number
  steps_total: number
  best_score: number | null
  passed: boolean
  updated_at: string
}

export interface TutorDone {
  text: string
  audio: string | null
  sources: string[]
  served_by: ServedBy[]
}

// Robot Lab

export interface SceneBody {
  name: string
  mesh?: string
  pos?: Vec3
  quat?: [number, number, number, number]
  size?: Vec3
  color?: string
  [k: string]: unknown
}

export interface RobotScene {
  bodies: SceneBody[]
  robot: { urdf_glb: string; joints: string[]; links?: unknown[]; [k: string]: unknown }
  objects: SceneBody[]
  targets: SceneBody[]
  cameras: Record<string, unknown>
}

export interface RobotRun {
  id: string
  mode: RunMode
  success: boolean | null
  at: string
}

export interface RobotInfo {
  program: RobotAction[]
  policy: PolicyInfo
  runs: RobotRun[]
}

export type RunMode = 'replay' | 'policy' | 'gr00t' | 'scripted'

export type RobotServerMsg =
  | { type: 'meta'; joints: string[]; objects: string[]; dt: number }
  | {
      type: 'state'
      t: number
      qpos: number[]
      objects: { name: string; pos: Vec3; quat: [number, number, number, number] }[]
      ee: Vec3
      gripper: number
      phase: string | null
    }
  | { type: 'camera'; name: 'exterior' | 'wrist'; jpeg: string }
  | { type: 'gr00t'; ms: number; instruction: string }
  | { type: 'done'; success: boolean; reason: string | null }
  | ErrorMsg

// Exchange

export type LicenseType = 'training' | 'robot_deploy' | 'exclusive'

export interface Listing {
  id: string
  skill_id: string
  title: string
  summary: string
  thumb: string | null
  preview_video: string | null
  expert: PersonRef
  plant: string
  industry: string
  robot_types: string[]
  verified: boolean
  consent: Consent
  price: Record<LicenseType, number>
  currency: string
  royalty_split: { expert: number; plant: number }
  licenses_sold: number
  rating: number | null
  created_at: string
  demo: boolean
}

export interface ListingDetail extends Listing {
  skill: Skill
  contents: { episodes: number; hours_of_motion: number; formats: string[] }
  terms: string
}

export interface CreateListing {
  skill_id: string
  price: Record<LicenseType, number>
  royalty_split: { expert: number; plant: number }
  industry: string
  robot_types: string[]
  consent: Consent
}

export interface LicenseResult {
  license_id: string
  receipt: {
    amount: number
    currency: string
    royalties: { to: string; amount: number }[]
  }
  download: string
}

export interface LicenseRecord {
  id: string
  listing_id: string
  license_type: LicenseType
  buyer_id?: string
  amount?: number
  currency?: string
  created_at?: string
  download?: string
}

export interface LibraryItem {
  license: LicenseRecord
  listing: Listing
}

export interface EarningsEntry {
  at: string
  listing_id: string
  skill_title: string
  buyer: string
  license_type: LicenseType
  amount: number
}

export interface Earnings {
  total: number
  currency: string
  by_month: [string, number][]
  entries: EarningsEntry[]
}

// Quality and safety audit (use case 5)

export type AuditStepStatus = 'done' | 'missing' | 'out_of_order'

export interface AuditStep {
  index: number
  title: string
  status: AuditStepStatus
  score: number | null
  expert_seconds: number | null
  /** Where the step starts in the worker's run (the backend may send [start, end]). */
  run_t: number | null
  run_t_end?: number | null
  run_seconds: number | null
  /** Targets as lists after normalisation (the backend may send a string or a list). */
  gaze_check: { expert_looked_at: string[]; worker_looked_at: string[]; ok: boolean | null } | null
}

export interface AuditSummary {
  steps_total: number
  done: number
  out_of_order: number
  missing: number
  gaze_checks_ok: number
  score: number | null
}

export interface AuditListItem {
  id: string
  worker: string
  created_at: string
  summary: AuditSummary | null
  narrative: string | null
  video: string | null
}

export interface Audit extends AuditListItem {
  skill_id: string
  steps: AuditStep[]
}

// ---------------------------------------------------------------------------------------------
// v2 jobs, logs and failures (CONTRACT 2). Shared by the step panels, Runs and the Box serve panels.

/** One log line of a job (`GET /api/jobs/{id}/log`, and `{"type":"log", ...}` on the job socket). */
export interface LogLine {
  n: number
  /** Unix seconds. */
  t: number
  level: 'info' | 'warn' | 'error' | 'debug' | 'trace' | string
  text: string
}

/** One thing to try, from the failure card. The backend may send a plain sentence instead. */
export interface FailureAction {
  label: string
  kind?: 'retry' | 'log' | 'command' | 'link'
  command?: string | null
  href?: string | null
}

/** tt-cli's failure card, classified server-side: diagnose, don't dump. */
export interface JobFailure {
  cause: string
  detail?: string | null
  evidence?: string | null
  consequence?: string | null
  actions?: (FailureAction | string)[]
  log_path?: string | null
  /** The log line the evidence came from, when the backend knows it. */
  log_line?: number | null
}

/** A job as the v2 app sends it (CONTRACT 2, docs/API.md "v2"): a superset of the v1 `Job`. */
export type JobStatusV2 = 'queued' | 'running' | 'cancelling' | 'done' | 'failed' | 'cancelled'

export interface JobStageV2 {
  name: string
  label?: string
  status: 'pending' | 'queued' | 'running' | 'done' | 'failed' | 'skipped' | 'cancelled'
  progress?: number | null
  ms?: number | null
  detail?: string | null
  models?: string[]
  /** The command that runs this stage alone, when it can. */
  cli?: string | null
}

export interface JobV2<R = Record<string, unknown>> {
  id: string
  kind: string
  skill_id: string | null
  status: JobStatusV2
  progress: number
  stage: string | null
  stages: JobStageV2[]
  /** The exact `tt tacit …` command that does what this job does (null for v1 robot jobs). */
  cli: string | null
  argv: string[] | null
  /** The last 50 lines; list items omit it. */
  log_tail?: LogLine[]
  /** A failure card when failed (v1 jobs may still send a plain string). */
  error: JobFailure | string | null
  result: R | null
  created_at?: string | null
  started_at?: string | null
  finished_at?: string | null
}

export const FINAL_JOB_STATUSES: readonly JobStatusV2[] = ['done', 'failed', 'cancelled']

/** Typed events on `WS /ws/jobs/{id}` between snapshots (snapshots have no `type`). */
export type JobEvent =
  | ({ type: 'log' } & LogLine)
  | { type: 'step'; key: string; state: 'start' | 'done' | 'fail' | 'skip'; label: string; detail: string }
  | { type: 'progress'; key: string; done: number; total: number; unit: string }
  | ({ type: 'error' } & JobFailure)

export type JobMessage = JobEvent | JobV2

export interface JobLogPage {
  lines: LogLine[]
  next: number
}

/** How a pipeline step runs: send `params` (edited) to `path`. */
export interface StepRun {
  method: 'POST' | string
  path: string
  params: Record<string, unknown>
}

/** One step of `GET /api/pipeline` or `GET /api/skills/{id}/pipeline` (CONTRACT 2). */
export interface PipelineStep {
  key: string
  title: string
  description: string
  /** Exact, shell-quoted; null when the step needs something that does not exist yet. */
  command: string | null
  argv: string[] | null
  runs_on: string
  /** `waiting` (DECISIONS 34): an earlier step must finish first; `summary` says which ("Needs 01: …"). */
  status: 'idle' | 'queued' | 'running' | 'done' | 'failed' | 'cancelled' | 'skipped' | 'waiting'
  job_id: string | null
  summary: string
  run: StepRun | null
  logs_command: string | null
  cancel_command: string | null
  /** Serve steps only. */
  group?: string
  bundle?: string
  /** An optional group (DECISIONS 22): Tacit works without it; only what needs it waits. */
  optional?: boolean
  /** The board's view of a serve step's group: ready, booting, blocked or absent. */
  state?: 'ready' | 'booting' | 'blocked' | 'absent' | string
  /** The skill step only (DECISIONS 29): one `run` job for the remaining steps, `tt tacit run <skill>`. */
  run_all?: { command: string; argv: string[]; run: StepRun } | null
}

/** `POST /api/pipeline/preview` (DECISIONS 25). */
export interface CommandPreview {
  /** Null when a positional is not known yet (`missing`). */
  command: string | null
  argv: string[] | null
  /** Edited params the grammar has no flag for: they still reach the job. */
  unrendered?: string[]
  /** Positionals nobody knows yet. */
  missing?: string[]
  /** Why there is no command (a live capture has no CLI equivalent, DECISIONS 32). */
  note?: string | null
}

// ---------------------------------------------------------------------------------------------
// Robot v2 (CONTRACT 3). Rates carry Wilson 95% intervals.

export interface Rate {
  k: number
  n: number
  rate: number
  ci: [number, number]
}

/** Every manifest has these from the moment its job is created (docs/API.md "Robot v2"). */
interface ManifestBase {
  status?: 'queued' | 'running' | 'done' | 'failed' | 'cancelled' | string
  job_id?: string | null
  created_at?: string
  started_at?: string | null
  finished_at?: string | null
  error?: unknown
}

export interface DatasetManifest extends ManifestBase {
  id: string
  skill_id: string
  task_hash: string
  source?: string
  observation?: string
  episodes: number
  kept: number
  generator: Rate
  frames: number
  frames_all?: number
  robot_hours: number
  episode_length?: { min: number; median: number; max: number }
  seed?: number
  size_bytes: number
  formats: string[]
  lerobot_validated: boolean
  validation?: { lerobot?: LeRobotValidation }
  path: string
}

export interface TaskCheck {
  task_hash?: string
  splits: Record<string, Rate>
  ok: boolean
  reason?: string | null
  job_id?: string | null
}

export interface SeedSummary {
  seed: number
  best_step: number | null
  best_sim_val: Rate | null
  best_val_loss: number | null
  final_loss: number | null
  final_val_loss: number | null
  /** Every simulated-validation checkpoint of this seed. */
  checkpoints?: { step: number; sim_val: Rate | null; val_loss: number | null }[]
}

export interface TrainRunInfo extends ManifestBase {
  id: string
  dataset_id: string
  policy: string
  config: Record<string, unknown>
  device: string
  /** The seed ids trained ([0, 1, 2]). */
  seeds: number[]
  best: { seed: number; step: number; sim_val: Rate | null; val_loss?: number | null; path?: string } | null
  seeds_summary?: SeedSummary[]
  data?: { train_episodes: number; val_episodes: number; train_frames: number }
  /** File names in the run's folder ("best.pt", "metrics.csv"). */
  files: string[]
}

export interface TrainMetricRow {
  seed: number
  step: number
  loss: number
  val_loss: number | null
  lr: number
  sim_val_k: number | null
  sim_val_n: number | null
  samples_per_s: number | null
}

export interface EvalSplit extends Rate {
  name: string
  baseline: Rate | null
  /** Newcombe's interval for the paired difference; McNemar exact; a, b, c, d the 2×2 table. */
  paired: { diff: number; ci: [number, number]; mcnemar_p: number; table?: { a: number; b: number; c: number; d: number } } | null
  /** By category: timeout_pick, timeout_place, dropped, wrong_place, incomplete, tracking, unreachable, sim_error, stopped, other. */
  failures: Record<string, number>
  top_reasons?: [string, number][]
  failed_seeds?: number[]
  time_to_success_s: number[]
  tasks_completed?: number
}

export interface EvalInfo extends ManifestBase {
  id: string
  target: string
  baseline: string | null
  task_hash?: string
  splits: EvalSplit[]
  episodes_url: string | null
  failure_media: string[]
  seconds?: number
  workers?: number
}

export interface ExportInfo extends ManifestBase {
  id: string
  source: string
  format: string
  files: { path: string; bytes: number; sha256: string }[]
  /**
   * How the export was checked: a sentence (npz), the LeRobot validator's report (lerobot, lerobot-v21),
   * the MCAP read-back (mcap) or ONNX Runtime against torch (onnx).
   */
  validation: { ok: boolean; detail: string | LeRobotValidation | McapValidation | OnnxValidation } | null
  /** MCAP only: every topic and how many messages it has. */
  topics?: { topic: string; type: string; messages: number }[]
}

export interface McapValidation {
  episodes: number
  files_read_back: number
  failed: { file: string; errors: string[] }[]
}

export interface OnnxValidation {
  max_abs_err: number | null
  tolerance: number
  samples: number
  runtime: string
}

export interface LeRobotValidation {
  ok: boolean
  version?: string
  episodes?: number
  frames?: number
  errors?: string[]
  checks?: string[]
}

/** The deployed policy server (`GET /api/v2/robot/deploy`); one per box. */
export interface DeployInfo {
  id: string
  run_id: string
  skill_id?: string
  target: string
  url: string
  port?: number
  healthy: boolean
  /** The server process is up (false once stopped). */
  running?: boolean
  /** The server's answers against the trained policy's on recorded observations. */
  parity: { ok: boolean; max_abs_err: number | null; tolerance?: number; samples?: number; backend?: string } | null
  latency_ms: { p50: number; p99: number } | null
  ready_s?: number
  started_at: string
  stopped_at?: string | null
  /** The last soak: closed-loop episodes against the server. */
  soak?: SoakResult | null
}

export interface SoakResult {
  seconds: number
  episodes: number
  success: Rate
  queries: number
  errors: number
  timeouts: number
  late?: number
  latency_ms: { p50: number; p99: number; max?: number }
  fallbacks?: number
  holds?: number
  lost?: number
}

/** The simulated task in short (`GET /api/v2/robot/{skill}` → `task.summary`). */
export interface TaskSummary {
  task_hash?: string
  /** "part -> vase" */
  tasks: string[]
  /** "part (box)" */
  objects: string[]
  bins: string[]
  /** Where the parts start, metres on the table. */
  spawn?: { x: [number, number]; y: [number, number] }
  observation?: string
  splits?: Record<string, number | { first_seed: number; episodes: number }>
  horizon_s?: number
}

export interface RobotOverview {
  skill_id: string
  /** The skill's robot program, from the capture. */
  program: RobotAction[] | null
  task: { spec?: unknown; hash?: string; summary?: TaskSummary | null; saved?: boolean; check: TaskCheck | null }
  datasets: DatasetManifest[]
  runs: TrainRunInfo[]
  evals: EvalInfo[]
  exports: ExportInfo[]
  deploy: DeployInfo | null
  presets: Record<string, unknown>
}
