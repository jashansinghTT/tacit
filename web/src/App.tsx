// SPDX-License-Identifier: Apache-2.0
// SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes, useLocation, useParams } from 'react-router-dom'
import { AppShell } from '@/components/layout/AppShell'
import { MOCK } from '@/lib/api/client'

const Models = lazy(() => import('@/pages/Models'))
const ModelPage = lazy(() => import('@/pages/Model'))
const TrainPage = lazy(() => import('@/pages/Train'))
const DatasetsPage = lazy(() => import('@/pages/Datasets'))
const Skills = lazy(() => import('@/pages/Skills'))
const NewSkill = lazy(() => import('@/pages/NewSkill'))
const SkillPage = lazy(() => import('@/pages/Skill'))
const Lessons = lazy(() => import('@/pages/Lessons'))
const Lesson = lazy(() => import('@/pages/Lesson'))
const Runs = lazy(() => import('@/pages/Runs'))
const BoxPage = lazy(() => import('@/pages/Box'))
const NotFound = lazy(() => import('@/pages/NotFound'))
// Mock builds only: the primitives gallery. Vite drops this import from the real build.
const Primitives = MOCK ? lazy(() => import('@/pages/dev/Primitives')) : null

/** Nothing while a lazy page loads: the shell is already on screen, and a flash would be noise. */
function PageFallback() {
  return <div className="min-h-full" aria-busy="true" aria-label="Loading" />
}

/** Old links keep working (design brief 8.3); the query string and hash come along. */
function Redirect({ to }: { to: string | ((params: Record<string, string | undefined>) => string) }) {
  const { search, hash } = useLocation()
  const params = useParams()
  const path = typeof to === 'string' ? to : to(params)
  const [p, q] = path.split('?')
  const query = [q, search.replace(/^\?/, '')].filter(Boolean).join('&')
  return <Navigate to={`${p}${query ? `?${query}` : ''}${hash}`} replace />
}

/** The Robot Lab's parts live in the skill's pipeline now: each lab mode opens its step there. */
const LAB_MODE_STEP: Record<string, string> = { replay: 'task', train: 'train', evaluate: 'eval', policy: 'eval', gr00t: 'eval' }

function RobotLabRedirect() {
  const { skillId } = useParams()
  const { search } = useLocation()
  const mode = new URLSearchParams(search).get('mode') ?? 'train'
  return <Navigate to={`/skills/${skillId}#step-${LAB_MODE_STEP[mode] ?? 'train'}`} replace />
}

export default function App() {
  return (
    <AppShell>
      <Suspense fallback={<PageFallback />}>
        <Routes>
          <Route path="/" element={<Models />} />
          <Route path="/models/:name" element={<ModelPage />} />
          <Route path="/train" element={<TrainPage />} />
          <Route path="/datasets" element={<DatasetsPage />} />
          <Route path="/skills" element={<Skills />} />
          <Route path="/new" element={<NewSkill />} />
          <Route path="/skills/:id" element={<SkillPage />} />
          <Route path="/lessons" element={<Lessons />} />
          <Route path="/lessons/:skillId" element={<Lesson />} />
          <Route path="/runs" element={<Runs />} />
          <Route path="/box" element={<BoxPage />} />
          <Route path="/robot/:skillId" element={<RobotLabRedirect />} />

          <Route path="/studio" element={<Redirect to="/new" />} />
          <Route path="/models" element={<Redirect to="/" />} />
          <Route path="/learn" element={<Redirect to="/lessons" />} />
          <Route path="/learn/:id" element={<Redirect to={(p) => `/lessons/${p.id}`} />} />
          <Route path="/team" element={<Redirect to="/lessons?tab=progress" />} />
          <Route path="/robot" element={<Redirect to="/skills" />} />
          <Route path="/exchange/*" element={<Redirect to="/skills" />} />
          <Route path="/library" element={<Redirect to="/skills" />} />
          <Route path="/earnings" element={<Redirect to="/skills" />} />
          <Route path="/home" element={<Redirect to="/" />} />
          {Primitives && <Route path="/_primitives" element={<Primitives />} />}
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </AppShell>
  )
}
