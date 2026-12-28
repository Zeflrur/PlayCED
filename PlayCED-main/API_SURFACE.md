# PlayCED Public JavaScript API Surface (window.FDIP)

- Plugin API Version: 1, plugins written for 1 still run
- Kernel API Version: 1
- Default Limits: {"maxDim": 32, "maxPairChecks": 50000000, "maxRetriesPerStep": 8, "maxScaleFactor": 256, "maxUnits": 20000, "opsCeiling": 200000}
- Formula Scope: n, k, r_step, r0, R, offset, tau, pi, phi, sin, cos, tan, sqrt, log, exp, abs, floor, ceil, PI, TAU, PHI

Nothing in the two lists below is taken away while its version stays the same. What that means for a plugin is in
[docs/PLUGIN_AUTHORING.md](docs/PLUGIN_AUTHORING.md), and what the functions do in [docs/PLUGINS.md](docs/PLUGINS.md).

## Leaving

What goes with the next plugin API. It still works, and a quiet note under the run history says which plugin uses it.

| What | Known since | Use instead |
|---|---|---|
| A class name as the last word of addToolbarButton or addCompletionAction | 0.8.12.0 | `{ className: "..." }` |

## Host Plugin API

| Symbol | Host | Sandbox Mock |
|---|---|---|
| FDIP.apiVersion | Yes | Yes |
| FDIP.registerSkeleton | Yes | Yes |
| FDIP.getPlugins | Yes | Yes |
| FDIP.registerPart | Yes | Yes |
| FDIP.registerExample | Yes | Yes |
| FDIP.getExamples | Yes | Yes |
| FDIP.tryExample | Yes | Yes |
| FDIP.registerExampleWindow | Yes | Yes |
| FDIP.registerBorderMaker | Yes | Yes |
| FDIP.registerStudioPart | Yes | Yes |
| FDIP.getStudioParts | Yes | Yes |
| FDIP.arrangeStudio | Yes | Yes |
| FDIP.addMenu | Yes | Yes |
| FDIP.getFace | Yes | Yes |
| FDIP.showPart | Yes | Yes |
| FDIP.fillPlaces | Yes | Yes |
| FDIP.onCleanup | Yes | Yes |
| FDIP.syncPlugins | Yes | Yes |
| FDIP.TAU | Yes | Yes |
| FDIP.PHI | Yes | Yes |
| FDIP.PRESETS | Yes | Yes |
| FDIP.addNote | Yes | Yes |
| FDIP.getUnit | Yes | Yes |
| FDIP.saveFile | Yes | Yes |
| FDIP.runAgain | Yes | Yes |
| FDIP.openNews | Yes | Yes |
| FDIP.openLook | Yes | Yes |
| FDIP.color | Yes | Yes |
| FDIP.board | Yes | Yes |
| FDIP.audit | Yes | Yes |
| FDIP.registerAudit | Yes | Yes |
| FDIP.limits | Yes | Yes |
| FDIP.cut | Yes | Yes |
| FDIP.toReport | Yes | Yes |
| FDIP.saveRun | Yes | Yes |
| FDIP.getSessions | Yes | Yes |
| FDIP.getLeader | Yes | Yes |
| FDIP.getAttempts | Yes | Yes |
| FDIP.showAttempt | Yes | Yes |
| FDIP.getShown | Yes | Yes |
| FDIP.watchShown | Yes | Yes |
| FDIP.takeThing | Yes | Yes |
| FDIP.things | Yes | Yes |
| FDIP.attemptLayout | Yes | Yes |
| FDIP.getCheckpoints | Yes | Yes |
| FDIP.getContainerOutline | Yes | Yes |
| FDIP.renderLayout | Yes | Yes |
| FDIP.layoutOf | Yes | Yes |
| FDIP.fitCanvas | Yes | Yes |
| FDIP.unitPath | Yes | Yes |
| FDIP.watchCanvas | Yes | Yes |
| FDIP.layoutPrefs | Yes | Yes |
| FDIP.getConfig | Yes | Yes |
| FDIP.getSettings | Yes | Yes |
| FDIP.setSettings | Yes | Yes |
| FDIP.openResults | Yes | Yes |
| FDIP.openSweepSet | Yes | Yes |
| FDIP.registerFormula | Yes | Yes |
| FDIP.addToolbarButton | Yes | Yes |
| FDIP.registerToolbarGroup | Yes | Yes |
| FDIP.getToolbar | Yes | Yes |
| FDIP.addCompletionAction | Yes | Yes |
| FDIP.onSweepComplete | Yes | Yes |
| FDIP.onRunComplete | Yes | Yes |
| FDIP.openPluginModal | Yes | Yes |
| FDIP.closePluginModal | Yes | Yes |
| FDIP.containsCircle | Yes | Yes |
| FDIP.getAllowedOverlapUnits | Yes | Yes |
| FDIP.theoreticalMinRadius | Yes | Yes |
| FDIP.theoreticalRadiusFor | Yes | Yes |
| FDIP.fullSizeCircle | Yes | Yes |
| FDIP.kernel | Yes | Yes |
| FDIP.registerGeometry | Yes | Yes |
| FDIP.registerStage | Yes | Yes |
| FDIP.registerSolverMode | Yes | Yes |
| FDIP.runPipeline | Yes | Yes |
| FDIP.registerConstraintTerm | Yes | Yes |
| FDIP.blueprint | Yes | Yes |
| FDIP.isPluginDisabled | Yes | Yes |
| FDIP.getDisabledPlugins | Yes | Yes |
| FDIP.setDisabledPlugins | Yes | Yes |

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
| FDIP.kernel.attemptConfig | Yes | Yes |
| FDIP.kernel.attemptSpec | Yes | Yes |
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
| FDIP.kernel.attemptTable | Yes | Yes |
| FDIP.kernel.attemptRecord | Yes | Yes |
| FDIP.kernel.closestPair | Yes | Yes |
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
| FDIP.kernel.settingLabel | Yes | Yes |
| FDIP.kernel.LENGTH_UNITS | Yes | Yes |
| FDIP.kernel.lengthText | Yes | Yes |
| FDIP.kernel.areaText | Yes | Yes |
| FDIP.kernel.settingIsLength | Yes | Yes |
| FDIP.kernel.fineness | Yes | Yes |
| FDIP.kernel.rowArrangement | Yes | Yes |
| FDIP.kernel.layoutTolerance | Yes | Yes |
| FDIP.kernel.rectangleOf | Yes | Yes |
| FDIP.kernel.rowsText | Yes | Yes |
| FDIP.kernel.containerWords | Yes | Yes |
| FDIP.kernel.describeSettings | Yes | Yes |
| FDIP.kernel.describeContainer | Yes | Yes |
| FDIP.kernel.unitOf | Yes | Yes |
| FDIP.kernel.unitSettings | Yes | Yes |
| FDIP.kernel.withUnitSize | Yes | Yes |
| FDIP.kernel.unitWords | Yes | Yes |
| FDIP.kernel.flatUnit | Yes | Yes |
| FDIP.kernel.containerOf | Yes | Yes |
| FDIP.kernel.zonesOf | Yes | Yes |
| FDIP.kernel.zonesText | Yes | Yes |
| FDIP.kernel.changedSettings | Yes | Yes |
| FDIP.kernel.positionsTable | Yes | Yes |
| FDIP.kernel.formulaText | Yes | Yes |
| FDIP.kernel.requestFrom | Yes | Yes |
| FDIP.kernel.unitSizeSteps | Yes | Yes |
| FDIP.kernel.shapeVertices | Yes | Yes |
| FDIP.kernel.overlapLength | Yes | Yes |
| FDIP.kernel.KernelError | Yes | Yes |
| FDIP.kernel.KernelHalt | Yes | Yes |

## Not for plugins

PlayCED's own pages use these among themselves. They may change at any time: `FDIP.getProject`, `FDIP.giveThings`, `FDIP.openFile`, `FDIP.openProject`, `FDIP.takeThings`, `FDIP.takes`.
