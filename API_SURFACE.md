# PlayCED Public JavaScript API Surface (window.FDIP)

- Kernel API Version: 1
- Default Limits: {"maxDim": 32, "maxPairChecks": 50000000, "maxRetriesPerStep": 8, "maxScaleFactor": 256, "maxUnits": 20000, "opsCeiling": 200000}
- Formula Scope: n, k, r_step, r0, R, offset, tau, pi, phi, sin, cos, tan, sqrt, log, exp, abs, floor, ceil, PI, TAU, PHI

## Host Plugin API

| Symbol | Host | Sandbox Mock |
|---|---|---|
| FDIP.TAU | Yes | Yes |
| FDIP.PHI | Yes | Yes |
| FDIP.PRESETS | Yes | Yes |
| FDIP.getSessions | Yes | Yes |
| FDIP.getLeader | Yes | Yes |
| FDIP.getCheckpoints | Yes | Yes |
| FDIP.getContainerOutline | Yes | Yes |
| FDIP.renderLayout | Yes | Yes |
| FDIP.fitCanvas | Yes | Yes |
| FDIP.watchCanvas | Yes | Yes |
| FDIP.layoutPrefs | Yes | Yes |
| FDIP.addNote | Yes | Yes |
| FDIP.saveRun | Yes | Yes |
| FDIP.saveFile | Yes | Yes |
| FDIP.getConfig | Yes | Yes |
| FDIP.registerFormula | Yes | Yes |
| FDIP.addToolbarButton | Yes | Yes |
| FDIP.addCompletionAction | Yes | Yes |
| FDIP.onSweepComplete | Yes | Yes |
| FDIP.onRunComplete | Yes | Yes |
| FDIP.registerSkeleton | Yes | Yes |
| FDIP.getPlugins | Yes | Yes |
| FDIP.registerPart | Yes | Yes |
| FDIP.getFace | Yes | Yes |
| FDIP.showPart | Yes | Yes |
| FDIP.onCleanup | Yes | Yes |
| FDIP.syncPlugins | Yes | Yes |
| FDIP.openPluginModal | Yes | Yes |
| FDIP.closePluginModal | Yes | Yes |
| FDIP.theoreticalMinRadius | Yes | Yes |
| FDIP.theoreticalRadiusFor | Yes | Yes |
| FDIP.fullSizeCircle | Yes | Yes |
| FDIP.containsCircle | Yes | Yes |
| FDIP.getAllowedOverlapUnits | Yes | Yes |
| FDIP.kernel | Yes | Yes |
| FDIP.registerGeometry | Yes | Yes |
| FDIP.registerStage | Yes | Yes |
| FDIP.registerSolverMode | Yes | Yes |
| FDIP.runPipeline | Yes | Yes |
| FDIP.registerConstraintTerm | Yes | Yes |
| FDIP.blueprint | Yes | Yes |

## Microkernel API

| Symbol | Host | Sandbox Mock |
|---|---|---|
| FDIP.kernel.apiVersion | Yes | Yes |
| FDIP.kernel.limits | Yes | Yes |
| FDIP.kernel.getEngine | Yes | Yes |
| FDIP.kernel.setEngine | Yes | Yes |
| FDIP.kernel.registerGeometry | Yes | Yes |
| FDIP.kernel.getGeometry | Yes | Yes |
| FDIP.kernel.listGeometries | Yes | Yes |
| FDIP.kernel.registerStage | Yes | Yes |
| FDIP.kernel.unregisterStage | Yes | Yes |
| FDIP.kernel.listStages | Yes | Yes |
| FDIP.kernel.registerSolverMode | Yes | Yes |
| FDIP.kernel.getSolverMode | Yes | Yes |
| FDIP.kernel.runPipeline | Yes | Yes |
| FDIP.kernel.createAttemptRunner | Yes | Yes |
| FDIP.kernel.runAttemptSync | Yes | Yes |
| FDIP.kernel.InlineExecutor | Yes | Yes |
| FDIP.kernel.verifyAttemptResult | Yes | Yes |
| FDIP.kernel.validateBatchJob | Yes | Yes |
| FDIP.kernel.pack | Yes | Yes |
| FDIP.kernel.unpack | Yes | Yes |
| FDIP.kernel.packLayout | Yes | Yes |
| FDIP.kernel.validatePatch | Yes | Yes |
| FDIP.kernel.validateVerdict | Yes | Yes |
| FDIP.kernel.validateProgress | Yes | Yes |
| FDIP.kernel.validateAttemptSpec | Yes | Yes |
| FDIP.kernel.Overlay | Yes | Yes |
| FDIP.kernel.RunState | Yes | Yes |
| FDIP.kernel.GridIndex | Yes | Yes |
| FDIP.kernel.computeEta | Yes | Yes |
| FDIP.kernel.hash64 | Yes | Yes |
| FDIP.kernel.canonicalJson | Yes | Yes |
| FDIP.kernel.sha256 | Yes | Yes |
| FDIP.kernel.hashCanonical | Yes | Yes |
| FDIP.kernel.makeRng | Yes | Yes |
| FDIP.kernel.computeManifestHash | Yes | Yes |
| FDIP.kernel.computeBuildIdentity | Yes | Yes |
| FDIP.kernel.getBuildIdentity | Yes | Yes |
| FDIP.kernel.analyzeEffectiveFit | Yes | Yes |
| FDIP.kernel.registerConstraintTerm | Yes | Yes |
| FDIP.kernel.unregisterConstraintTerm | Yes | Yes |
| FDIP.kernel.evaluateEnergy | Yes | Yes |
| FDIP.kernel.compileQUBO | Yes | Yes |
| FDIP.kernel.decodeQUBO | Yes | Yes |
| FDIP.kernel.scoreQuboSamples | Yes | Yes |
| FDIP.kernel.foldEventLog | Yes | Yes |
| FDIP.kernel.checkLayout | Yes | Yes |
| FDIP.kernel.summarizeRun | Yes | Yes |
| FDIP.kernel.verifyBlueprint | Yes | Yes |
| FDIP.kernel.verifyBlueprintSteps | Yes | Yes |
| FDIP.kernel.validateBlueprint | Yes | Yes |
| FDIP.kernel.exportBlueprint | Yes | Yes |
| FDIP.kernel.trimBlueprint | Yes | Yes |
| FDIP.kernel.importBlueprint | Yes | Yes |
| FDIP.kernel.diffBlueprints | Yes | Yes |
| FDIP.kernel.buildBlueprint | Yes | Yes |
| FDIP.kernel.getLastBlueprint | Yes | Yes |
| FDIP.kernel.setLastBlueprint | Yes | Yes |
| FDIP.kernel.clearLastBlueprint | Yes | Yes |
| FDIP.kernel.run | Yes | Yes |
| FDIP.kernel.makeDefaultCircleGeometry | Yes | Yes |
| FDIP.kernel.makeDefaultNdSphereGeometry | Yes | Yes |
| FDIP.kernel.containerFor | Yes | Yes |
| FDIP.kernel.legacyUnitToUnit | Yes | Yes |
| FDIP.kernel.evalFormula | Yes | Yes |
| FDIP.kernel.FORMULA_PARAMS | Yes | Yes |
| FDIP.kernel.parseExpr | Yes | Yes |
| FDIP.kernel.compileExpr | Yes | Yes |
| FDIP.kernel.explainExpr | Yes | Yes |
| FDIP.kernel.EXPR_FUNCS | Yes | Yes |
| FDIP.kernel.legacyStack | Yes | Yes |
| FDIP.kernel.FORMULAS | Yes | Yes |
| FDIP.kernel.SETTINGS | Yes | Yes |
| FDIP.kernel.getSetting | Yes | Yes |
| FDIP.kernel.putSetting | Yes | Yes |
| FDIP.kernel.settingValue | Yes | Yes |
| FDIP.kernel.cleanSettings | Yes | Yes |
| FDIP.kernel.checkSettings | Yes | Yes |
| FDIP.kernel.settingMatters | Yes | Yes |
| FDIP.kernel.describeSettings | Yes | Yes |
| FDIP.kernel.describeContainer | Yes | Yes |
| FDIP.kernel.changedSettings | Yes | Yes |
| FDIP.kernel.positionsTable | Yes | Yes |
| FDIP.kernel.formulaText | Yes | Yes |
| FDIP.kernel.requestFrom | Yes | Yes |
| FDIP.kernel.unitSizeSteps | Yes | Yes |
| FDIP.kernel.shapeVertices | Yes | Yes |
| FDIP.kernel.overlapLength | Yes | Yes |
| FDIP.kernel.KernelError | Yes | Yes |
| FDIP.kernel.KernelHalt | Yes | Yes |
