# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: flows.spec.ts >> the rest >> F5 robot lab: train, evaluate at least 80% over 20 trials, GR00T run streams frames
- Location: e2e/flows.spec.ts:447:3

# Error details

```
Error: policy success rate shown

expect(received).toBeGreaterThanOrEqual(expected)

Expected: >= 80
Received:    0
```

# Page snapshot

```yaml
- generic [ref=e3]:
  - link "Skip to content" [ref=e4] [cursor=pointer]:
    - /url: "#main"
  - banner [ref=e5]:
    - generic [ref=e6]:
      - link "Tacit home" [ref=e7] [cursor=pointer]:
        - /url: /
        - generic [ref=e8]: tacit
      - navigation "Main" [ref=e18]:
        - link "Studio" [ref=e19] [cursor=pointer]:
          - /url: /studio
        - link "Skills" [ref=e20] [cursor=pointer]:
          - /url: /skills
        - link "Learn" [ref=e21] [cursor=pointer]:
          - /url: /learn
        - link "Robot Lab" [ref=e22] [cursor=pointer]:
          - /url: /robot
        - link "Exchange" [ref=e24] [cursor=pointer]:
          - /url: /exchange
        - link "Team" [ref=e25] [cursor=pointer]:
          - /url: /team
        - link "Box" [ref=e26] [cursor=pointer]:
          - /url: /box
      - generic [ref=e27]:
        - link "9/9 models · 4 chips" [ref=e28] [cursor=pointer]:
          - /url: /box
        - button "Show me" [ref=e33] [cursor=pointer]
        - button "Priya Raman Manager" [ref=e37] [cursor=pointer]:
          - generic [ref=e39]:
            - generic [ref=e40]: Priya Raman
            - generic [ref=e41]: Manager
  - main [ref=e45]:
    - generic [ref=e46]:
      - generic [ref=e47]:
        - navigation "Breadcrumb" [ref=e48]:
          - link "Robot Lab" [ref=e50] [cursor=pointer]:
            - /url: /robot
          - generic [ref=e51]: QA Arranging dried stems in a vase
        - generic [ref=e55]: Do · Robot Lab
        - heading "QA Arranging dried stems in a vase" [level=1] [ref=e56]
        - generic [ref=e57]:
          - generic [ref=e58]:
            - generic [aria-hidden] [ref=e59]: MC
            - text: Maria Chen
          - generic [ref=e60]:
            - generic [ref=e61]: ·
            - generic [ref=e62]: part → vase ×4
          - generic [ref=e63]:
            - generic [ref=e64]: ·
            - text: Franka Panda in MuJoCo
      - generic [ref=e65]:
        - link "All skills" [ref=e66] [cursor=pointer]:
          - /url: /robot
        - link "Skill" [ref=e67] [cursor=pointer]:
          - /url: /skills/sk_2cb426f5
    - list [ref=e72]:
      - listitem [ref=e73]:
        - button "01 Human demo 5 steps 45 s by Maria" [ref=e74] [cursor=pointer]:
          - generic [ref=e75]: 01 Human demo
          - generic [ref=e77]:
            - generic [ref=e78]: "5"
            - generic [ref=e79]: steps
          - generic [ref=e80]: 45 s by Maria
      - listitem [ref=e81]:
        - generic [ref=e82]:
          - generic [ref=e83]: 02 Program
          - generic [ref=e85]:
            - generic [ref=e86]: "8"
            - generic [ref=e87]: actions
          - generic [ref=e88]: part → vase ×4
      - listitem [ref=e89]:
        - button "03 Sim demos 200 demos randomised · scripted 18% success" [ref=e90] [cursor=pointer]:
          - generic [ref=e91]: 03 Sim demos
          - generic [ref=e93]:
            - generic [ref=e94]: "200"
            - generic [ref=e95]: demos
          - generic [ref=e96]: randomised · scripted 18% success
      - listitem [ref=e97]:
        - button "04 Policy 0.048 loss 30 epochs · trained just now" [ref=e98] [cursor=pointer]:
          - generic [ref=e99]: 04 Policy
          - generic [ref=e101]:
            - generic [ref=e102]: "0.048"
            - generic [ref=e103]: loss
          - generic [ref=e104]: 30 epochs · trained just now
      - listitem [ref=e105]:
        - button "05 Trials in progress 0 % success 0/3 so far" [ref=e106] [cursor=pointer]:
          - generic [ref=e107]:
            - generic [ref=e108]: 05 Trials
            - generic "in progress" [ref=e109]
          - generic [ref=e110]:
            - generic [ref=e111]: "0"
            - generic [ref=e112]: "% success"
          - generic [ref=e113]: 0/3 so far
    - generic [ref=e114]:
      - generic [ref=e116]:
        - generic [ref=e117]:
          - generic "Robot simulation view" [ref=e118]:
            - generic: vase
            - generic: part
          - generic:
            - generic [ref=e121]: At rest · home pose
            - generic [ref=e123]:
              - radiogroup "Camera view" [ref=e124]:
                - radio "Overview" [checked] [ref=e125] [cursor=pointer]
                - radio "Front" [ref=e128] [cursor=pointer]
                - radio "Top" [ref=e130] [cursor=pointer]
                - radio "GR00T cam" [ref=e132] [cursor=pointer]
              - button "Hide labels" [pressed] [ref=e135] [cursor=pointer]
              - button "Hide gripper trail" [pressed] [ref=e140] [cursor=pointer]
              - button "Reset view" [ref=e145] [cursor=pointer]
        - generic [ref=e149]:
          - generic [ref=e150]:
            - button "Play the recorded run" [disabled] [ref=e151]
            - button "Play from the start" [disabled] [ref=e154]
            - slider "Scrub the run" [disabled] [ref=e160]: "0"
            - group "Playback speed" [ref=e161]:
              - button "0.25×" [disabled] [ref=e162]
              - button "0.5×" [disabled] [ref=e163]
              - button "1×" [disabled] [pressed] [ref=e164]
              - button "2×" [disabled] [ref=e165]
            - generic [ref=e166]: 00:00.00
          - generic [ref=e167]:
            - generic [ref=e168]:
              - generic [ref=e170]:
                - generic [ref=e171]: J1
                - generic [ref=e172]: 0°
              - generic [ref=e177]:
                - generic [ref=e178]: J2
                - generic [ref=e179]: "-20°"
              - generic [ref=e184]:
                - generic [ref=e185]: J3
                - generic [ref=e186]: 0°
              - generic [ref=e191]:
                - generic [ref=e192]: J4
                - generic [ref=e193]: "-135°"
              - generic [ref=e198]:
                - generic [ref=e199]: J5
                - generic [ref=e200]: 0°
              - generic [ref=e205]:
                - generic [ref=e206]: J6
                - generic [ref=e207]: 115°
              - generic [ref=e212]:
                - generic [ref=e213]: J7
                - generic [ref=e214]: 45°
            - generic [ref=e218]:
              - generic [ref=e220]:
                - generic [ref=e221]: Grip
                - generic [ref=e222]: 80 mm
              - generic [ref=e225]:
                - generic [ref=e226]: TCP xyz (m)
                - generic [ref=e227]: –
      - generic [ref=e229]:
        - tablist "Robot Lab modes" [ref=e230]:
          - tab "Replay 44 s" [ref=e231] [cursor=pointer]:
            - generic [ref=e240]: Replay
            - generic [ref=e241]: 44 s
          - tab "Train trained" [ref=e242] [cursor=pointer]:
            - generic [ref=e257]: Train
            - generic [ref=e258]: trained
          - tab "Evaluate 3/20" [selected] [ref=e259] [cursor=pointer]:
            - generic [ref=e266]: Evaluate
            - generic [ref=e267]: 3/20
          - tab "Policy ready" [ref=e269] [cursor=pointer]:
            - generic [ref=e275]: Policy
            - generic [ref=e276]: ready
          - tab "GR00T chip 3" [ref=e277] [cursor=pointer]:
            - generic [ref=e284]: GR00T
            - generic [ref=e285]: chip 3
        - tabpanel "Evaluate 3/20" [ref=e286]:
          - generic [ref=e287]:
            - heading "Evaluate" [level=2] [ref=e288]
            - generic [ref=e289]: 3/20
          - generic [ref=e291]:
            - paragraph [ref=e292]: Each trial is a new randomised scene the policy has never seen (trial seeds are kept apart from training). A trial succeeds when every object ends in its target.
            - generic [ref=e293]:
              - generic [ref=e294]:
                - generic [ref=e295]: Trials
                - radiogroup "Trials" [ref=e296]:
                  - radio "10" [ref=e297] [cursor=pointer]
                  - radio "20" [checked] [ref=e299] [cursor=pointer]
                  - radio "50" [ref=e302] [cursor=pointer]
              - button "Evaluating…" [disabled]
            - generic [ref=e304]:
              - img "success rate 0%" [ref=e305]:
                - generic [ref=e309]: "0"
              - generic [ref=e312]:
                - generic [ref=e313]:
                  - text: "0"
                  - generic [ref=e314]: /3
                - generic [ref=e315]: Trial 4 of 20…
                - generic [ref=e316]: Below the 80% bar
            - generic [ref=e317]:
              - generic [ref=e318]:
                - heading "Trials · 3/20" [level=3] [ref=e319]
                - generic [ref=e320]: click one to watch it
              - generic [ref=e321]:
                - 'button "Trial 1, seed 0: failed (timed out during pick part), 1890 steps. Click to watch it." [ref=e322] [cursor=pointer]'
                - 'button "Trial 2, seed 1: failed (timed out during pick part), 1890 steps. Click to watch it." [ref=e326] [cursor=pointer]'
                - 'button "Trial 3, seed 2: failed (timed out during pick part), 1890 steps. Click to watch it." [ref=e330] [cursor=pointer]'
                - 'button "Trial 4, seed 3: running" [disabled] [ref=e334]':
                  - generic [ref=e335]: "4"
                - 'button "Trial 5, seed 4: not run yet" [disabled] [ref=e336]':
                  - generic [ref=e337]: "5"
                - 'button "Trial 6, seed 5: not run yet" [disabled] [ref=e338]':
                  - generic [ref=e339]: "6"
                - 'button "Trial 7, seed 6: not run yet" [disabled] [ref=e340]':
                  - generic [ref=e341]: "7"
                - 'button "Trial 8, seed 7: not run yet" [disabled] [ref=e342]':
                  - generic [ref=e343]: "8"
                - 'button "Trial 9, seed 8: not run yet" [disabled] [ref=e344]':
                  - generic [ref=e345]: "9"
                - 'button "Trial 10, seed 9: not run yet" [disabled] [ref=e346]':
                  - generic [ref=e347]: "10"
                - 'button "Trial 11, seed 10: not run yet" [disabled] [ref=e348]':
                  - generic [ref=e349]: "11"
                - 'button "Trial 12, seed 11: not run yet" [disabled] [ref=e350]':
                  - generic [ref=e351]: "12"
                - 'button "Trial 13, seed 12: not run yet" [disabled] [ref=e352]':
                  - generic [ref=e353]: "13"
                - 'button "Trial 14, seed 13: not run yet" [disabled] [ref=e354]':
                  - generic [ref=e355]: "14"
                - 'button "Trial 15, seed 14: not run yet" [disabled] [ref=e356]':
                  - generic [ref=e357]: "15"
                - 'button "Trial 16, seed 15: not run yet" [disabled] [ref=e358]':
                  - generic [ref=e359]: "16"
                - 'button "Trial 17, seed 16: not run yet" [disabled] [ref=e360]':
                  - generic [ref=e361]: "17"
                - 'button "Trial 18, seed 17: not run yet" [disabled] [ref=e362]':
                  - generic [ref=e363]: "18"
                - 'button "Trial 19, seed 18: not run yet" [disabled] [ref=e364]':
                  - generic [ref=e365]: "19"
                - 'button "Trial 20, seed 19: not run yet" [disabled] [ref=e366]':
                  - generic [ref=e367]: "20"
            - generic [ref=e368]:
              - heading "Why trials failed" [level=3] [ref=e370]
              - list [ref=e371]:
                - listitem [ref=e372]:
                  - generic [ref=e373]: 3×
                  - generic [ref=e374]: timed out during pick part
                  - generic [ref=e375]: seed 0, 1, 2
    - generic [ref=e376]:
      - generic [ref=e377]:
        - generic [ref=e379]:
          - generic [ref=e380]: History
          - heading "Recent runs" [level=2] [ref=e381]
        - generic [ref=e387]:
          - generic [ref=e392]: No runs yet
          - generic [ref=e393]: Replay the human, run the policy or GR00T; every run lands here.
      - generic [ref=e394]:
        - generic [ref=e396]:
          - generic [ref=e397]: Written from the capture
          - heading "Robot program" [level=2] [ref=e398]
        - list [ref=e404]:
          - listitem [ref=e405]:
            - generic [ref=e406]: "01"
            - generic [ref=e407]: pick
            - generic [ref=e409]: part
          - listitem [ref=e410]:
            - generic [ref=e411]: "02"
            - generic [ref=e412]: place
            - generic [ref=e414]: vase
          - listitem [ref=e415]:
            - generic [ref=e416]: "03"
            - generic [ref=e417]: pick
            - generic [ref=e419]: part
          - listitem [ref=e420]:
            - generic [ref=e421]: "04"
            - generic [ref=e422]: place
            - generic [ref=e424]: vase
          - listitem [ref=e425]:
            - generic [ref=e426]: "05"
            - generic [ref=e427]: pick
            - generic [ref=e429]: part
          - listitem [ref=e430]:
            - generic [ref=e431]: "06"
            - generic [ref=e432]: place
            - generic [ref=e434]: vase
          - listitem [ref=e435]:
            - generic [ref=e436]: "07"
            - generic [ref=e437]: pick
            - generic [ref=e439]: part
          - listitem [ref=e440]:
            - generic [ref=e441]: "08"
            - generic [ref=e442]: place
            - generic [ref=e444]: vase
        - paragraph [ref=e445]: Objects and bins come from the expert’s capture; the sim gives each a shape and a fixed colour, and bins sit along the far edge of the table.
  - status
```

# Test source

```ts
  378 |   })
  379 |   await run.shot('narration')
  380 |   // Practice on the fake camera: a live match score and a hint.
  381 |   await page.getByTestId('seg-practise').click()
  382 |   await page.getByTestId('practice-start').click()
  383 |   await expect(page.getByTestId('practice-stage')).toHaveAttribute('data-state', /live|running|tracking/, { timeout: 20_000 })
  384 |   await run.time('first practice score', 5, async () => {
  385 |     await expect(page.getByTestId('score-ring')).toContainText(/\d/, { timeout: 30_000 })
  386 |   })
  387 |   await run.time('practice hint shown', 10, async () => {
  388 |     await expect(page.getByTestId('practice-hint')).toBeVisible({ timeout: 45_000 })
  389 |   })
  390 |   await page.waitForTimeout(3000)
  391 |   run.note(`practice: score ${(await page.getByTestId('score-ring').innerText()).replace(/\s+/g, ' ')}; hint "${(await page.getByTestId('practice-hint').innerText()).trim()}"`)
  392 |   await run.shot('practice')
  393 |   await page.getByTestId('practice-stop').click()
  394 |   // Tutor by text: streamed text, then spoken sentences.
  395 |   const answers = page.getByTestId('tutor-answer')
  396 |   const n0 = await answers.count()
  397 |   await page.getByTestId('tutor-input').fill('Why does the first step matter?')
  398 |   const heardBefore = await playedAudio(page, '/media/tts/')
  399 |   await page.getByTestId('tutor-send').click()
  400 |   await run.time('tutor text: first words', 3, async () => {
  401 |     await expect(answers.nth(n0).getByTestId('tutor-answer-text')).not.toBeEmpty({ timeout: 30_000 })
  402 |   })
  403 |   await run.time('tutor text: answer complete', 30, async () => {
  404 |     await expect(answers.nth(n0)).toHaveAttribute('data-status', 'done', { timeout: 120_000 })
  405 |   })
  406 |   await run.time('tutor text: answer spoken', 15, async () => {
  407 |     await expect.poll(() => playedAudio(page, '/media/tts/'), { timeout: 120_000, message: 'the tutor answer was not spoken' }).toBeGreaterThan(heardBefore + 0.3)
  408 |   })
  409 |   if ((sk.steps[0]?.why ?? '').trim()) {
  410 |     const said = await answers.nth(n0).getByTestId('tutor-answer-text').innerText()
  411 |     expect(said, 'the tutor declined a question the record answers (QA-15)').not.toMatch(/not sure|don't know|do not know|ask (a|your) supervisor|can(no|')t (answer|say)/i)
  412 |   }
  413 |   await run.shot('tutor-text')
  414 |   // Tutor by voice: the fake microphone plays question.wav.
  415 |   const questionText = fs.readFileSync(path.join(MEDIA, 'question.txt'), 'utf8').trim()
  416 |   await page.getByTestId('tutor-mic').click()
  417 |   await expect(page.getByTestId('tutor-recording')).toBeVisible()
  418 |   await page.waitForTimeout(7000)
  419 |   if (await page.getByTestId('tutor-recording').isVisible().catch(() => false)) await page.getByTestId('tutor-mic').click()
  420 |   await run.time('tutor voice: question transcribed', 5, async () => {
  421 |     await expect(answers).toHaveCount(n0 + 2, { timeout: 60_000 })
  422 |     await expect
  423 |       .poll(async () => {
  424 |         const line = transcriptLine(await page.getByTestId('tutor-question').last().innerText())
  425 |         return words(line).size >= 3 && precision(line, questionText) >= 0.8
  426 |       }, { timeout: 90_000, message: 'the spoken question was not transcribed' })
  427 |       .toBeTruthy()
  428 |   })
  429 |   const asked = transcriptLine(await page.getByTestId('tutor-question').last().innerText())
  430 |   run.note(`voice question heard as: ${asked}`)
  431 |   await run.time('tutor voice: answer complete', 30, async () => {
  432 |     await expect(answers.last()).toHaveAttribute('data-status', 'done', { timeout: 120_000 })
  433 |   })
  434 |   await expect(answers.last().getByTestId('tutor-answer-text')).not.toBeEmpty()
  435 |   await run.shot('tutor-voice')
  436 |   // Quiz and certificate.
  437 |   await page.getByTestId('rail-quiz').click()
  438 |   for (const [qi, q] of sk.quiz.entries()) await page.getByTestId(`quiz-q-${qi}-c-${q.answer}`).click()
  439 |   await page.getByTestId('quiz-submit').click()
  440 |   await expect(page.getByTestId('quiz-result')).toHaveAttribute('data-passed', 'true', { timeout: 20_000 })
  441 |   await expect(page.getByTestId('certificate-image')).toBeVisible({ timeout: 20_000 })
  442 |   await run.shot('certificate')
  443 | }
  444 | 
  445 | // ------------------------------------------------------------------------------------ F5, F6, F7
  446 | test.describe('the rest', () => {
  447 |   test('F5 robot lab: train, evaluate at least 80% over 20 trials, GR00T run streams frames', async ({ page }, info) => {
  448 |     test.setTimeout(40 * 60_000)
  449 |     const run = new Run(page, info)
  450 |     await persona(page, 'u_priya')
  451 |     const skillId = await sharedSkill(page)
  452 |     await page.goto(`/robot/${skillId}`)
  453 |     await expect(page.getByTestId('sim-viewer')).toBeVisible({ timeout: 30_000 })
  454 |     await expect(page.getByTestId('robot-program')).toBeVisible()
  455 |     await page.waitForTimeout(1500)
  456 |     await run.shot('robot-lab')
  457 |     await page.getByTestId('mode-train').click()
  458 |     await page.getByTestId('run-train').click()
  459 |     await run.time('train the policy (UI)', 300, async () => {
  460 |       await expect(page.getByTestId('train-progress')).toHaveAttribute('data-status', /done|failed/, { timeout: 30 * 60_000 })
  461 |     })
  462 |     await expect(page.getByTestId('train-progress')).toHaveAttribute('data-status', 'done')
  463 |     await expect(page.getByTestId('loss-chart')).toBeVisible()
  464 |     await run.shot('trained')
  465 |     await page.getByTestId('mode-evaluate').click()
  466 |     await page.getByTestId('run-evaluate').click()
  467 |     // The score reads "17/20" (or a percentage).
  468 |     const score = /(\d+)\s*\/\s*(\d+)|(\d+)\s*%/
  469 |     await run.time('evaluate 20 trials (UI)', 180, async () => {
  470 |       await expect(page.getByTestId('trial-cell')).toHaveCount(20, { timeout: 10 * 60_000 })
  471 |       await expect(page.getByTestId('eval-score')).toContainText(score, { timeout: 10 * 60_000 })
  472 |     })
  473 |     await page.waitForTimeout(2000)
  474 |     const m = (await page.getByTestId('eval-score').innerText()).match(score)
  475 |     const pct = m?.[3] ? Number(m[3]) : m ? (100 * Number(m[1])) / Number(m[2]) : 0
  476 |     run.note(`evaluation shows ${(await page.getByTestId('eval-score').innerText()).trim()} (${pct.toFixed(0)}%)`)
  477 |     await run.shot('evaluated')
> 478 |     expect(pct, 'policy success rate shown').toBeGreaterThanOrEqual(80)
      |                                              ^ Error: policy success rate shown
  479 |     await page.getByTestId('mode-gr00t').click()
  480 |     await page.getByTestId('run-gr00t').click()
  481 |     await run.time('GR00T camera frames appear', 10, async () => {
  482 |       for (const cam of ['exterior', 'wrist']) {
  483 |         await expect
  484 |           .poll(async () => page.getByTestId(`camera-${cam}`).locator('img').evaluate((i: HTMLImageElement) => i.naturalWidth), { timeout: 60_000 })
  485 |           .toBeGreaterThan(0)
  486 |       }
  487 |     })
  488 |     await expect(page.getByTestId('gr00t-latency')).toContainText(/\d+\s*ms/, { timeout: 30_000 })
  489 |     await page.waitForTimeout(5000)
  490 |     run.note(`GR00T latency panel: ${(await page.getByTestId('gr00t-latency').innerText()).replace(/\s+/g, ' ')}`)
  491 |     await run.shot('gr00t-run')
  492 |     await run.finish()
  493 |     expect(run.consoleErrors, `console errors:\n${run.consoleErrors.join('\n')}`).toEqual([])
  494 |   })
  495 | 
  496 |   test('F6 exchange: list, license as buyer, download the pack, earnings show the royalty', async ({ page }, info) => {
  497 |     const run = new Run(page, info)
  498 |     await persona(page, 'u_maria')
  499 |     const skillId = await sharedSkill(page)
  500 |     const expert = (await api<{ expert: { id: string } }>(page, `/api/skills/${skillId}`)).expert.id
  501 |     const before = await api<{ total: number }>(page, '/api/earnings', { user: expert })
  502 |     await page.goto('/')
  503 |     await page.evaluate((e) => localStorage.setItem('tacit.persona', e), expert)
  504 |     await page.goto(`/exchange/sell/${skillId}`)
  505 |     await expect(page.getByTestId('sell-steps')).toBeVisible({ timeout: 20_000 })
  506 |     await run.shot('sell-check')
  507 |     // Walk the wizard: check, consent (the expert confirms), prices, split, market, review.
  508 |     for (const step of ['check', 'consent', 'prices', 'split', 'market']) {
  509 |       await expect(page.getByTestId(`sell-step-${step}`)).toBeVisible({ timeout: 15_000 })
  510 |       if (step === 'consent') {
  511 |         await page.getByTestId('consent-confirm').click()
  512 |         await run.shot('sell-consent')
  513 |       }
  514 |       await expect(page.getByTestId('sell-next')).toBeEnabled({ timeout: 15_000 })
  515 |       await page.getByTestId('sell-next').click()
  516 |     }
  517 |     await expect(page.getByTestId('sell-step-review')).toBeVisible({ timeout: 15_000 })
  518 |     await run.shot('sell-review')
  519 |     await run.time('publish the listing', 3, async () => {
  520 |       await page.getByTestId('sell-publish').click()
  521 |       await expect(page.getByTestId('sell-published')).toBeVisible({ timeout: 20_000 })
  522 |     })
  523 |     await page.getByTestId('open-listing').click()
  524 |     await expect(page).toHaveURL(/\/exchange\/lst_/)
  525 |     const listingId = page.url().split('/exchange/')[1].split(/[?#]/)[0]
  526 |     remember('listings', listingId)
  527 |     run.note(`listing ${listingId}`)
  528 |     // The buyer licenses it.
  529 |     await page.evaluate(() => localStorage.setItem('tacit.persona', 'u_atlas'))
  530 |     await page.reload()
  531 |     await expect(page.getByTestId('license-panel')).toBeVisible({ timeout: 20_000 })
  532 |     await expect(page.getByTestId('verification-certificate')).toBeVisible()
  533 |     await run.shot('listing')
  534 |     await page.getByTestId('license-option-robot_deploy').click()
  535 |     await page.getByTestId('license-button').click()
  536 |     await page.getByTestId('agree-terms').click()
  537 |     await run.time('license (UI)', 3, async () => {
  538 |       await page.getByTestId('confirm-license').click()
  539 |       await expect(page.getByTestId('license-receipt')).toBeVisible({ timeout: 20_000 })
  540 |     })
  541 |     await expect(page.getByTestId('receipt-amount')).toContainText('499')
  542 |     await expect(page.getByTestId(`royalty-${expert}`)).toContainText('349.3')
  543 |     await run.shot('receipt')
  544 |     const [dl] = await Promise.all([page.waitForEvent('download', { timeout: 60_000 }), page.getByTestId('download-pack').click()])
  545 |     const file = path.join(RUN_DIR, `pack-${Date.now()}.zip`)
  546 |     await dl.saveAs(file)
  547 |     const names = zipNames(file)
  548 |     fs.unlinkSync(file)
  549 |     run.note(`pack: ${names.length} files`)
  550 |     for (const n of ['skill.json', 'SOP.md', 'motion/tracks.json', 'certificates/verification.json', 'certificates/consent.json', 'LICENSE.txt']) {
  551 |       expect(names.some((x) => x.endsWith(n)), `pack lacks ${n}`).toBeTruthy()
  552 |     }
  553 |     expect(names.filter((n) => /\.(mp4|webm|mov|avi|mkv|m4v|y4m)$/i.test(n)), 'video in the pack').toEqual([])
  554 |     // The expert sees the royalty.
  555 |     await page.evaluate((e) => localStorage.setItem('tacit.persona', e), expert)
  556 |     await page.goto('/earnings')
  557 |     const after = await api<{ total: number }>(page, '/api/earnings', { user: expert })
  558 |     expect(after.total - before.total, 'the royalty reached the expert (others may license meanwhile)').toBeGreaterThanOrEqual(349.29)
  559 |     await expect(page.getByTestId('earnings-total')).toBeVisible({ timeout: 20_000 })
  560 |     await expect(page.getByTestId('earnings-ledger')).toContainText('349.3')
  561 |     await page.waitForTimeout(2500) // the chart animates in
  562 |     await run.shot('earnings')
  563 |     await run.finish()
  564 |     expect(run.consoleErrors, `console errors:\n${run.consoleErrors.join('\n')}`).toEqual([])
  565 |   })
  566 | 
  567 |   test('F7 box page shows all nine models healthy on four chips', async ({ page }, info) => {
  568 |     const run = new Run(page, info)
  569 |     await persona(page, 'u_priya')
  570 |     await run.time('box page', 3, async () => {
  571 |       await page.goto('/box')
  572 |       await expect(page.getByTestId('chip-map')).toBeVisible()
  573 |     })
  574 |     for (const id of [0, 1, 2, 3]) {
  575 |       await expect(page.getByTestId(`chip-panel-${id}`)).toBeVisible()
  576 |       await expect(page.getByTestId(`chip-panel-${id}`).getByText(/^ok$/i).first(), `chip ${id} status badge`).toBeVisible()
  577 |     }
  578 |     const rows = page.locator('[data-testid^="model-"]')
```