/**
 * GENERATED FILE -- DO NOT EDIT.
 *
 * Written by `npm run codegen` (web/scripts/generate-api-types.mjs) from
 * tests/fixtures/openapi.json, which is itself written from the live FastAPI
 * app by `uv run python scripts/write_openapi.py`.
 *
 * To change anything here, change the API in src/quviz/api/, then rerun both
 * generators. src/api/schema.gen.test.ts regenerates this file from the
 * fixture and fails on any difference, so an edit made here by hand does not
 * survive `npm test`.
 */

export interface paths {
    "/": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Root */
        get: operations["root__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Health */
        get: operations["health_api_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/one-d/catalog": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One D Catalog
         * @description The eleven experiments: parameters, live lattices, static values, views, demos.
         */
        get: operations["one_d_catalog_api_one_d_catalog_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/one-d/evolution": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One D Evolution
         * @description All 121 frames of one setting, with per-frame diagnostics and verdicts.
         */
        get: operations["one_d_evolution_api_one_d_evolution_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/one-d/stationary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * One D Stationary
         * @description Levels, the dx/dx/2/dx/4 ladder, the box estimate and every verdict of one setting.
         */
        get: operations["one_d_stationary_api_one_d_stationary_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/orbitals/catalog": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Orbital Catalog
         * @description Curated presets that have immediately recognizable geometry.
         */
        get: operations["orbital_catalog_api_orbitals_catalog_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/orbitals/current-field": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Current Field
         * @description Probability-flow streamlines.
         *
         *     Real stationary orbitals have zero current; the payload is then empty and
         *     carries a warning rather than an error, because "no flow" is the physically
         *     correct answer rather than a failure.
         */
        get: operations["current_field_api_orbitals_current_field_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/orbitals/isosurface": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Isosurface */
        get: operations["isosurface_api_orbitals_isosurface_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/orbitals/metadata": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Metadata */
        get: operations["metadata_api_orbitals_metadata_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/orbitals/point-cloud": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Point Cloud */
        get: operations["point_cloud_api_orbitals_point_cloud_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/orbitals/slice": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Orbital Slice
         * @description One scalar field of an eigenstate on a principal plane through the origin.
         *
         *     The extent is derived from the state and reported; it is not a parameter.
         *     ``resolution`` is bounded here only by the outermost limits both payloads
         *     share -- the parity rule and the ``n``-dependent floor live in the builder,
         *     which raises, and those refusals arrive as a 422 naming the reason.
         *
         *     This is the only eigenstate route that exposes ``a_mu``: a slice is where
         *     the reduced-mass length is legible, because it rescales both the derived
         *     extent and the amplitude scale the phase mask is referenced to.
         */
        get: operations["orbital_slice_api_orbitals_slice_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/radial/catalog": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Radial Catalog
         * @description The three spherical radial experiments and their parameter lattices.
         */
        get: operations["radial_catalog_api_radial_catalog_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/radial/stationary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Radial Stationary
         * @description Radial eigenstates, effective potential, convergence ladder and diagnostics.
         */
        get: operations["radial_stationary_api_radial_stationary_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/superposition/catalog": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Superposition Catalog
         * @description Presets chosen to make the physics legible, including a negative control.
         */
        get: operations["superposition_catalog_api_superposition_catalog_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/superposition/current-field": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Superposition Current Field
         * @description Probability-flow streamlines of a superposition, with its continuity residual.
         */
        get: operations["superposition_current_field_api_superposition_current_field_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/superposition/isosurface": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Superposition Isosurface
         * @description The :math:`|\Psi(t)|^2` level set of a superposition at one instant.
         */
        get: operations["superposition_isosurface_api_superposition_isosurface_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/superposition/slice": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Superposition Slice
         * @description One scalar field of a superposition on a principal plane at one instant.
         *
         *     The largest term sets both the extent and the resolution floor, so a
         *     resolution that is honest for a 1s slice can be refused here; the refusal
         *     names the shell that demands more samples.
         */
        get: operations["superposition_slice_api_superposition_slice_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/two-d/catalog": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Two D Catalog
         * @description The four two-dimensional experiments and their parameter lattices.
         */
        get: operations["two_d_catalog_api_two_d_catalog_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/two-d/evolution": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Two D Evolution
         * @description 2D Strang FFT evolution ledger, screen interference, and paired QV2D/1 field reference.
         */
        get: operations["two_d_evolution_api_two_d_evolution_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/two-d/field": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Two D Field
         * @description Compact ``QV2D/1`` binary stream for any 2D stationary or evolution setting.
         */
        get: operations["two_d_field_api_two_d_field_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/two-d/stationary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Two D Stationary
         * @description 2D stationary energies, symmetry labels, and paired QV2D/1 field reference.
         */
        get: operations["two_d_stationary_api_two_d_stationary_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /**
         * BasisKind
         * @description Angular basis used to represent hydrogenic states.
         * @enum {string}
         */
        BasisKind: "complex" | "real";
        /**
         * CurrentFieldPayload
         * @description Probability-flow streamlines with the numbers needed to judge them.
         *
         *     Geometry and magnitude stay separate: vertices are evenly spaced in arc
         *     length, and ``speed`` carries |j|/rho per vertex. Rendering must not encode
         *     speed as spacing, or the picture would show the same quantity twice.
         */
        CurrentFieldPayload: {
            /** Arc Step Bohr */
            arc_step_bohr: number;
            /** Continuity Absolute Residual */
            continuity_absolute_residual: number;
            /** Continuity Probe Count */
            continuity_probe_count: number;
            /** Continuity Residual */
            continuity_residual: number;
            /** Continuity Scale */
            continuity_scale: number;
            /**
             * Continuity Scale Kind
             * @enum {string}
             */
            continuity_scale_kind: "stationary_current" | "analytic_zero_current";
            /** Extent Bohr */
            extent_bohr: number;
            /**
             * Integration Rule
             * @default rk4_arc_length
             */
            integration_rule: string;
            /** Lines */
            lines: number[][][];
            /** Max Speed */
            max_speed: number;
            metadata: components["schemas"]["OrbitalMetadata"];
            /** Seed Count */
            seed_count: number;
            /** Seed Density Floor */
            seed_density_floor: number;
            /** Speed */
            speed: number[][];
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /**
         * IsosurfacePayload
         * @description Indexed mesh with per-vertex phase for GPU coloring.
         */
        IsosurfacePayload: {
            /** Captured Probability Mass */
            captured_probability_mass: number;
            /** Density Level */
            density_level: number;
            /** Extent Bohr */
            extent_bohr: number;
            /** Faces */
            faces: number[][];
            /** Finite Grid Density Integral */
            finite_grid_density_integral: number;
            /** Grid Resolution */
            grid_resolution: number;
            /** Grid Spacing Bohr */
            grid_spacing_bohr: number;
            /**
             * Integration Rule
             * @default tensor_product_simpson
             */
            integration_rule: string;
            metadata: components["schemas"]["OrbitalMetadata"];
            /** Normals */
            normals: number[][];
            /** Phase */
            phase: number[];
            /** Requested Probability Mass */
            requested_probability_mass: number;
            /** Vertices */
            vertices: number[][];
        };
        /**
         * LevelResult
         * @description One exported stationary state on the display grid.
         */
        LevelResult: {
            /** Box Flag */
            box_flag: boolean;
            /**
             * Classification
             * @enum {string}
             */
            classification: "bound" | "box";
            /** Energy Hartree */
            energy_hartree: number;
            /** Label */
            label: string;
            /** Level */
            level: number;
            /** Metrics */
            metrics: components["schemas"]["Metric"][];
            /** Nodes */
            nodes: number | null;
            /** Psi Imag */
            psi_imag: number[] | null;
            /** Psi Real */
            psi_real: number[];
            /** Turning Points Bohr */
            turning_points_bohr: number[];
        };
        /**
         * Metric
         * @description A number the stage, the trust card or a caption can quote, with its evidence.
         */
        Metric: {
            /** Error */
            error: number | null;
            /** Id */
            id: string;
            /** Label */
            label: string;
            /** Reference */
            reference: number | null;
            /**
             * Reference Kind
             * @enum {string}
             */
            reference_kind: "解析解" | "离散精确谱" | "超越方程的根" | "Richardson 外推" | "动量平均透射率" | "两能级公式" | "周期化解析解" | "无";
            /**
             * Scope
             * @enum {string}
             */
            scope: "level" | "run" | "frame";
            /**
             * State
             * @enum {string}
             */
            state: "ok" | "warn" | "error" | "info";
            /** Threshold */
            threshold: number | null;
            /** Unit */
            unit: string | null;
            /** Value */
            value: number;
        };
        /**
         * ObservableKind
         * @description Physical quantity represented by a scene asset.
         * @enum {string}
         */
        ObservableKind: "wavefunction" | "probability_density" | "phase" | "probability_current";
        /**
         * OneDBoxEstimate
         * @description E_R(X) - E_R(2X) per level (spec D22), with the below-precision flags.
         */
        OneDBoxEstimate: {
            /** Below Precision */
            below_precision: boolean[];
            /** Box Error Estimate Hartree */
            box_error_estimate_hartree: number[];
            /** X Max Doubled Bohr */
            x_max_doubled_bohr: number;
            /** X Min Doubled Bohr */
            x_min_doubled_bohr: number;
        };
        /**
         * OneDConvergence
         * @description The dx, dx/2, dx/4 ladder, Richardson values and observed orders.
         */
        OneDConvergence: {
            /** Dx Bohr */
            dx_bohr: number[];
            /** Energies Hartree */
            energies_hartree: number[][];
            /** Grid Error Estimate Hartree */
            grid_error_estimate_hartree: number[];
            /** Observed Order */
            observed_order: (number | null)[];
            point_sampling: components["schemas"]["OneDPointSampling"] | null;
            /** Reference Hartree */
            reference_hartree: (number | null)[];
            /** Richardson Hartree */
            richardson_hartree: number[];
        };
        /**
         * OneDDeliberateDemo
         * @description A static combination whose warnings are intended, with the reason.
         */
        OneDDeliberateDemo: {
            /** Combination */
            combination: components["schemas"]["OneDParameterValue"][];
            /** Note */
            note: string;
            /** Warning Ids */
            warning_ids: ("resolution" | "box" | "wall" | "time_step" | "split_energy" | "order" | "near_degenerate")[];
        };
        /** OneDDeliberateDemoNote */
        OneDDeliberateDemoNote: {
            /** Note */
            note: string;
            /** Warning Ids */
            warning_ids: ("resolution" | "box" | "wall" | "time_step" | "split_energy" | "order" | "near_degenerate")[];
        };
        /**
         * OneDEvolutionMetadata
         * @description Stationary metadata plus the time-stepping record (spec D8, D11).
         */
        OneDEvolutionMetadata: {
            /**
             * Boundary
             * @enum {string}
             */
            boundary: "dirichlet" | "periodic";
            deliberate_demo: components["schemas"]["OneDDeliberateDemoNote"] | null;
            /** Display Stride */
            display_stride: number;
            /** Dt Au */
            dt_au: number;
            /** Duration Au */
            duration_au: number;
            /** Dx Bohr */
            dx_bohr: number;
            /** E Ref Hartree */
            e_ref_hartree: number;
            /** Energy0 Hartree */
            energy0_hartree: number;
            /** Experiment */
            experiment: string;
            /** Jumps On Nodes */
            jumps_on_nodes: boolean;
            /** Parameters */
            parameters: components["schemas"]["OneDParameterValue"][];
            /** Points */
            points: number;
            /**
             * Potential Sampling
             * @enum {string}
             */
            potential_sampling: "point" | "cell-average";
            /** References */
            references: string[];
            /** Scheme */
            scheme: ("crank-nicolson" | "split-operator") | null;
            /** Sign Convention */
            sign_convention: string;
            /** Steps */
            steps: number;
            /** Substeps Per Frame */
            substeps_per_frame: number;
            /** Title */
            title: string;
            units: components["schemas"]["OneDUnits"];
            walls: components["schemas"]["OneDWalls"];
            /** Warnings */
            warnings: components["schemas"]["OneDWarning"][];
            /** X Max Bohr */
            x_max_bohr: number;
            /** X Min Bohr */
            x_min_bohr: number;
        };
        /**
         * OneDEvolutionPayload
         * @description ``GET /api/one-d/evolution``: all 121 frames plus per-frame diagnostics.
         */
        OneDEvolutionPayload: {
            /** Density Max */
            density_max: number;
            /** First Edge Frame */
            first_edge_frame: number | null;
            /** Headline Metric Ids */
            headline_metric_ids: {
                [key: string]: string[];
            };
            metadata: components["schemas"]["OneDEvolutionMetadata"];
            /** Metrics */
            metrics: components["schemas"]["Metric"][];
            /** Potential Hartree */
            potential_hartree: number[];
            potential_knots: components["schemas"]["OneDPotentialKnots"] | null;
            /** Psi Imag */
            psi_imag: number[][];
            /** Psi Real */
            psi_real: number[][];
            /** Reference Density */
            reference_density: number[][] | null;
            /** Series */
            series: components["schemas"]["Series"][];
            /** Times Au */
            times_au: number[];
            /** Trust */
            trust: components["schemas"]["Metric"][];
            /** Warnings */
            warnings: components["schemas"]["OneDWarning"][];
            /** X Bohr */
            x_bohr: number[];
        };
        /**
         * OneDExperiment
         * @description One entry of ``GET /api/one-d/catalog``.
         */
        OneDExperiment: {
            /** Chapter */
            chapter: number;
            /** Default View */
            default_view: string;
            /** Deliberate Demos */
            deliberate_demos: components["schemas"]["OneDDeliberateDemo"][];
            /** Frame Count */
            frame_count: number | null;
            /** Headline Metric Ids */
            headline_metric_ids: {
                [key: string]: string[];
            };
            /** Id */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "stationary" | "evolution";
            /** Level Count */
            level_count: number | null;
            /** Overlays */
            overlays: string[];
            /** Parameters */
            parameters: components["schemas"]["OneDParameter"][];
            /** Summary */
            summary: string;
            /** Title */
            title: string;
            /** Views */
            views: string[];
        };
        /**
         * OneDMetadata
         * @description What was computed, on which grid, with which boundary, sampling and verdicts.
         */
        OneDMetadata: {
            /**
             * Boundary
             * @enum {string}
             */
            boundary: "dirichlet" | "periodic";
            deliberate_demo: components["schemas"]["OneDDeliberateDemoNote"] | null;
            /** Display Stride */
            display_stride: number;
            /** Dx Bohr */
            dx_bohr: number;
            /** Experiment */
            experiment: string;
            /** Jumps On Nodes */
            jumps_on_nodes: boolean;
            /** Parameters */
            parameters: components["schemas"]["OneDParameterValue"][];
            /** Points */
            points: number;
            /**
             * Potential Sampling
             * @enum {string}
             */
            potential_sampling: "point" | "cell-average";
            /** References */
            references: string[];
            /** Scheme */
            scheme: ("crank-nicolson" | "split-operator") | null;
            /** Sign Convention */
            sign_convention: string;
            /** Title */
            title: string;
            units: components["schemas"]["OneDUnits"];
            walls: components["schemas"]["OneDWalls"];
            /** Warnings */
            warnings: components["schemas"]["OneDWarning"][];
            /** X Max Bohr */
            x_max_bohr: number;
            /** X Min Bohr */
            x_min_bohr: number;
        };
        /**
         * OneDParameter
         * @description One catalogue parameter: a number lattice or a list of choices.
         */
        OneDParameter: {
            /** Default */
            default: number | string;
            /** Id */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "number" | "choice";
            /** Label */
            label: string;
            /** Live Choices */
            live_choices: (number | string)[] | null;
            /** Live Max */
            live_max: number | null;
            /** Live Min */
            live_min: number | null;
            /** Live Step */
            live_step: number | null;
            /** Static Values */
            static_values: (number | string)[];
            /** Unit */
            unit: string | null;
        };
        /**
         * OneDParameterValue
         * @description One ``{id, value}`` pair of an ordered parameter echo.
         */
        OneDParameterValue: {
            /** Id */
            id: string;
            /** Value */
            value: number | string;
        };
        /**
         * OneDPointSampling
         * @description The one-sided point-sampled ladder (finite well only), for contrast.
         */
        OneDPointSampling: {
            /** Energies Hartree */
            energies_hartree: number[][];
            /** Observed Order */
            observed_order: (number | null)[];
        };
        /**
         * OneDPotentialKnots
         * @description Exact steps of a piecewise-constant potential (each edge listed twice).
         */
        OneDPotentialKnots: {
            /** V Hartree */
            v_hartree: number[];
            /** X Bohr */
            x_bohr: number[];
        };
        /**
         * OneDStationaryPayload
         * @description ``GET /api/one-d/stationary``: levels, ladder, box estimate, verdicts.
         */
        OneDStationaryPayload: {
            box: components["schemas"]["OneDBoxEstimate"] | null;
            convergence: components["schemas"]["OneDConvergence"] | null;
            /** Headline Metric Ids */
            headline_metric_ids: {
                [key: string]: string[];
            };
            /** Levels */
            levels: components["schemas"]["LevelResult"][];
            metadata: components["schemas"]["OneDMetadata"];
            /** Metrics */
            metrics: components["schemas"]["Metric"][];
            /** Potential Hartree */
            potential_hartree: number[];
            potential_knots: components["schemas"]["OneDPotentialKnots"] | null;
            /** Trust */
            trust: components["schemas"]["Metric"][];
            /** Warnings */
            warnings: components["schemas"]["OneDWarning"][];
            /** X Bohr */
            x_bohr: number[];
        };
        /**
         * OneDUnits
         * @description Electron atomic units (hbar = m_e = 1), stated in every payload.
         */
        OneDUnits: {
            /**
             * Energy
             * @default hartree
             * @constant
             */
            energy: "hartree";
            /**
             * Length
             * @default bohr
             * @constant
             */
            length: "bohr";
            /**
             * Particle
             * @default electron
             * @constant
             */
            particle: "electron";
            /**
             * Time
             * @default hbar/hartree
             * @constant
             */
            time: "hbar/hartree";
            /**
             * Wavefunction
             * @default bohr^-1/2
             * @constant
             */
            wavefunction: "bohr^-1/2";
        };
        /** OneDWalls */
        OneDWalls: {
            /**
             * Left
             * @enum {string}
             */
            left: "physical" | "computational" | "periodic";
            /**
             * Right
             * @enum {string}
             */
            right: "physical" | "computational" | "periodic";
        };
        /**
         * OneDWarning
         * @description A server verdict shown verbatim (JSON shape ``Warning`` in the contracts).
         */
        OneDWarning: {
            /**
             * Id
             * @enum {string}
             */
            id: "resolution" | "box" | "wall" | "time_step" | "split_energy" | "order" | "near_degenerate";
            /** Text */
            text: string;
        };
        /**
         * OrbitalMetadata
         * @description Metadata that keeps physical semantics attached to rendered data.
         */
        OrbitalMetadata: {
            /** Color Semantics */
            color_semantics: string;
            /** Coordinate Convention */
            coordinate_convention: string;
            /** Energy Hartree */
            energy_hartree: number;
            /** Geometry Semantics */
            geometry_semantics: string;
            /** Label */
            label: string;
            /**
             * Length Unit
             * @default bohr
             */
            length_unit: string;
            /**
             * Normalization
             * @default integral(|psi|^2 dV)=1
             */
            normalization: string;
            observable: components["schemas"]["ObservableKind"];
            /** @description Radial distribution P(r) of this eigenstate, computed from the analytic R_nl with the same Z and a_mu; null only when those scales cannot represent it in float64, in which case a warning says so. */
            radial_profile?: components["schemas"]["RadialProfile"] | null;
            /** References */
            references: string[];
            representation: components["schemas"]["RepresentationKind"];
            /** Spherical Harmonic Convention */
            spherical_harmonic_convention: string;
            state: components["schemas"]["QuantumStateSpec"];
            /** Warnings */
            warnings?: string[];
        };
        /**
         * PrincipalPlane
         * @description Cartesian plane through the origin on which a slice is sampled.
         *
         *     Each member names its in-plane axes in ``(u, v)`` order; the frames
         *     themselves, including the right-handed ``xz`` normal ``-y``, live in
         *     :mod:`quviz.physics.planes`.
         * @enum {string}
         */
        PrincipalPlane: "xy" | "xz" | "yz";
        /**
         * QuantumStateSpec
         * @description A reproducible hydrogenic state specification.
         */
        QuantumStateSpec: {
            /**
             * A Mu
             * @default 1
             */
            a_mu: number;
            /** @default real */
            basis: components["schemas"]["BasisKind"];
            /** L */
            l: number;
            /** M */
            m: number;
            /** N */
            n: number;
            /**
             * Z
             * @default 1
             */
            z: number;
        };
        /**
         * RadialConvergenceRow
         * @description One grid point of the N/2 -> N -> 2N refinement ladder for the lowest level.
         */
        RadialConvergenceRow: {
            /** Energy Hartree */
            energy_hartree: number;
            /** Error Hartree */
            error_hartree: number | null;
            /** Observed Order */
            observed_order: number | null;
            /** Points */
            points: number;
        };
        /**
         * RadialExperiment
         * @description One entry of ``GET /api/radial/catalog``.
         */
        RadialExperiment: {
            /** Chapter */
            chapter: number;
            /** Id */
            id: string;
            /** Level Count */
            level_count: number;
            /** Parameters */
            parameters: components["schemas"]["RadialParameter"][];
            /** Summary */
            summary: string;
            /** Title */
            title: string;
        };
        /**
         * RadialLevel
         * @description One radial eigenstate u_{n,ell}(r) = r R_{n,ell}(r) with diagnostics.
         */
        RadialLevel: {
            /**
             * Classification
             * @enum {string}
             */
            classification: "bound" | "box";
            /** Ell */
            ell: number;
            /** Energy Error Hartree */
            energy_error_hartree: number | null;
            /** Energy Hartree */
            energy_hartree: number;
            /** K */
            k: number;
            /** Kato Cusp Error */
            kato_cusp_error: number | null;
            /** Kato Cusp Ratio */
            kato_cusp_ratio: number | null;
            /** Label */
            label: string;
            /** Mean R2 Bohr2 */
            mean_r2_bohr2: number;
            /** Mean R Bohr */
            mean_r_bohr: number;
            /** N Effective */
            n_effective: number;
            /** Node Count */
            node_count: number;
            /** Radial Density */
            radial_density: number[];
            /** Reference Energy Hartree */
            reference_energy_hartree: number | null;
            /**
             * Reference Kind
             * @enum {string}
             */
            reference_kind: "解析解" | "超越方程的根" | "Richardson 外推" | "无";
            /** U Values */
            u_values: number[];
        };
        /**
         * RadialParameter
         * @description One selectable parameter in the radial experiment catalogue.
         */
        RadialParameter: {
            /** Default */
            default: number | string;
            /** Id */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "number" | "choice";
            /** Label */
            label: string;
            /** Live Choices */
            live_choices: (number | string)[];
            /** Static Values */
            static_values: (number | string)[];
            /** Unit */
            unit: string | null;
        };
        /**
         * RadialParameterValue
         * @description One ``{id, value}`` pair in catalogue order.
         */
        RadialParameterValue: {
            /** Id */
            id: string;
            /** Value */
            value: number | string;
        };
        /**
         * RadialProfile
         * @description Radial probability distribution ``P(r) = r^2 |R_nl(r)|^2`` of one eigenstate.
         *
         *     Computed in Python from the analytic hydrogenic radial function with the
         *     same ``Z`` and ``a_mu`` as the metadata it is attached to; the browser only
         *     draws it. ``radial_density`` integrates to one over ``[0, inf)``; the
         *     sampled range stops once at least 99.9 % of that mass is inside.
         */
        RadialProfile: {
            /**
             * Energy Levels Hartree
             * @description E_k = -(Z^2 / a_mu) / (2 k^2) in hartree for k = 1 .. max(n + 2, 5), the same reduced-mass convention as energy_hartree.
             */
            energy_levels_hartree: number[];
            /**
             * Expectation R Bohr
             * @description <r> = (a_mu / (2 Z)) [3 n^2 - l (l + 1)] in bohr, analytic.
             */
            expectation_r_bohr: number;
            /**
             * Most Probable R Bohr
             * @description Radius of the global maximum of P(r) in bohr, grid-refined, 9 significant digits.
             */
            most_probable_r_bohr: number;
            /**
             * Nodes Bohr
             * @description The n - l - 1 radial node radii in bohr (Laguerre roots), ascending.
             */
            nodes_bohr: number[];
            /**
             * R Bohr
             * @description Ascending radii in bohr, r_bohr[0] == 0; the last radius encloses at least 99.9% of the radial probability. Denser near the nucleus (quadratic spacing).
             */
            r_bohr: number[];
            /**
             * Radial Density
             * @description P(r) = r^2 |R_nl(r)|^2 in bohr^-1 at each radius, 9 significant digits.
             */
            radial_density: number[];
        };
        /**
         * RadialStationaryPayload
         * @description Response payload of ``GET /api/radial/stationary``.
         */
        RadialStationaryPayload: {
            /** Bound Count */
            bound_count: number;
            /** Box Error Hartree */
            box_error_hartree: number;
            /** Convergence */
            convergence: components["schemas"]["RadialConvergenceRow"][];
            /** Effective Potential Hartree */
            effective_potential_hartree: number[];
            /** Ell */
            ell: number;
            /** Experiment */
            experiment: string;
            /** Levels */
            levels: components["schemas"]["RadialLevel"][];
            /**
             * Mapping
             * @enum {string}
             */
            mapping: "exponential" | "quadratic" | "uniform";
            /** Observed Order */
            observed_order: number | null;
            /** Orthonormality Error */
            orthonormality_error: number;
            /** Parameters */
            parameters: components["schemas"]["RadialParameterValue"][];
            /** Points */
            points: number;
            /** Potential Hartree */
            potential_hartree: number[];
            /** R Bohr */
            r_bohr: number[];
            /** R Max Bohr */
            r_max_bohr: number;
            /** Richardson Energy Hartree */
            richardson_energy_hartree: number | null;
            /** Title */
            title: string;
            units: components["schemas"]["RadialUnits"];
            /** Warnings */
            warnings: components["schemas"]["RadialWarning"][];
        };
        /**
         * RadialUnits
         * @description Electron atomic units (hbar = m_e = 1).
         */
        RadialUnits: {
            /**
             * Energy
             * @default hartree
             * @constant
             */
            energy: "hartree";
            /**
             * Length
             * @default bohr
             * @constant
             */
            length: "bohr";
            /**
             * Particle
             * @default electron
             * @constant
             */
            particle: "electron";
            /**
             * Radial Density
             * @default bohr^-1
             * @constant
             */
            radial_density: "bohr^-1";
            /**
             * Reduced Wavefunction
             * @default bohr^-1/2
             * @constant
             */
            reduced_wavefunction: "bohr^-1/2";
        };
        /**
         * RadialWarning
         * @description Server-side numerical or physical warning for a radial solve.
         */
        RadialWarning: {
            /**
             * Id
             * @enum {string}
             */
            id: "resolution" | "box" | "unbound_state" | "cusp" | "no_bound_state";
            /** Text */
            text: string;
        };
        /**
         * RepresentationKind
         * @description Rendering representation, deliberately separate from the observable.
         * @enum {string}
         */
        RepresentationKind: "point_cloud" | "isosurface" | "slice" | "streamlines";
        /**
         * Series
         * @description One per-frame curve (121 values), optionally with its reference curve.
         */
        Series: {
            /** Id */
            id: string;
            /** Label */
            label: string;
            /**
             * Reference Kind
             * @enum {string}
             */
            reference_kind: "解析解" | "离散精确谱" | "超越方程的根" | "Richardson 外推" | "动量平均透射率" | "两能级公式" | "周期化解析解" | "无";
            /** Reference Values */
            reference_values: number[] | null;
            /**
             * Scale
             * @enum {string}
             */
            scale: "linear" | "log";
            /** Threshold */
            threshold: number | null;
            /** Unit */
            unit: string | null;
            /** Values */
            values: number[];
        };
        /**
         * SliceObservable
         * @description Scalar field a slice reports on its plane.
         *
         *     This is deliberately narrower than :class:`ObservableKind`: a slice carries
         *     real and imaginary wavefunction components as separate fields, and it has no
         *     slice representation of a vector-valued probability current.
         * @enum {string}
         */
        SliceObservable: "probability_density" | "wavefunction_real" | "wavefunction_imag" | "phase";
        /**
         * SlicePayload
         * @description A plane section of one eigenstate's scalar field.
         */
        SlicePayload: {
            /** Extent Bohr */
            extent_bohr: number;
            /**
             * Layout
             * @default row_major_v_rows_u_columns
             * @constant
             */
            layout: "row_major_v_rows_u_columns";
            /**
             * Length Unit
             * @default bohr
             */
            length_unit: string;
            /**
             * Masked Value Sentinel
             * @default 0
             */
            masked_value_sentinel: number;
            /** Max Amplitude On Plane */
            max_amplitude_on_plane: number;
            metadata: components["schemas"]["OrbitalMetadata"];
            /** Normal */
            normal: number[];
            /** Origin Bohr */
            origin_bohr: number[];
            /** Phase Mask Amplitude Scale */
            phase_mask_amplitude_scale?: number | null;
            /** Phase Mask Amplitude Threshold */
            phase_mask_amplitude_threshold?: number | null;
            /** Phase Mask Numeric Floor */
            phase_mask_numeric_floor?: number | null;
            /** Phase Mask Relative Amplitude */
            phase_mask_relative_amplitude?: number | null;
            /** Phase Masked Fraction */
            phase_masked_fraction?: number | null;
            plane: components["schemas"]["PrincipalPlane"];
            /** Resolution */
            resolution: number;
            slice_observable: components["schemas"]["SliceObservable"];
            /** Spacing Bohr */
            spacing_bohr: number;
            /** U Axis */
            u_axis: number[];
            /** V Axis */
            v_axis: number[];
            /** Valid Mask */
            valid_mask?: boolean[] | null;
            /** Value Unit */
            value_unit: string;
            /** Values */
            values: number[];
        };
        /**
         * SuperpositionCatalogEntry
         * @description One client-ready preset, including its builder-derived capabilities.
         */
        SuperpositionCatalogEntry: {
            /**
             * Default Representation
             * @description Representation a client opens this preset with: 'isosurface' when the route-default superposition isosurface request (resolution 65, probability_mass 0.90, time 0, Z = 1, a_mu = 1) builds in both bases, otherwise 'slice', which slice_resolution_floor always admits. Derived by running that request through the route's own workload guard and builder, not by a duplicated rule.
             * @enum {string}
             */
            default_representation: "isosurface" | "slice";
            /** Id */
            id: string;
            /** Label */
            label: string;
            /** Note */
            note: string;
            /** Period Au */
            period_au: number;
            /**
             * Slice Resolution Floor
             * @description First odd uniform grid accepted by the superposition slice builder for this preset; independent of Z and a_mu because all relevant lengths scale together.
             */
            slice_resolution_floor: number;
            /**
             * Streamline Seed Count Max
             * @description Largest seed_count accepted by both superposition current-field workload guards for this preset in either basis at the route-default arc_step; independent of Z and a_mu because the extent and default arc step scale together.
             */
            streamline_seed_count_max: number;
            /** Terms */
            terms: string;
        };
        /**
         * SuperpositionCurrentPayload
         * @description Probability-flow streamlines of a superposition at one instant.
         *
         *     For a non-stationary state, ``continuity_residual`` is the full statement
         *     ``d(rho)/dt + div j = 0``, normalized by a time-independent root-sum-square
         *     transition-coherence reference and audited at four phases of every
         *     distinct energy gap. A stationary non-zero flow instead uses
         *     ``max|j| / L_d``; a spatial
         *     state proved real up to global phase reports analytic zero with no probes
         *     or phase samples. ``density_rate_scale`` remains the instantaneous value
         *     for transparency, but is never the non-stationary denominator.
         */
        SuperpositionCurrentPayload: {
            /** Arc Step Bohr */
            arc_step_bohr: number;
            /** Continuity Absolute Residual */
            continuity_absolute_residual: number;
            /** Continuity Phase Count */
            continuity_phase_count: number;
            /** Continuity Probe Count */
            continuity_probe_count: number;
            /** Continuity Residual */
            continuity_residual: number;
            /** Continuity Scale */
            continuity_scale: number;
            /**
             * Continuity Scale Kind
             * @enum {string}
             */
            continuity_scale_kind: "transition_coherence" | "stationary_current" | "analytic_zero_current";
            /** Density Rate Scale */
            density_rate_scale: number;
            /** Extent Bohr */
            extent_bohr: number;
            /**
             * Integration Rule
             * @default rk4_arc_length
             */
            integration_rule: string;
            /** Lines */
            lines: number[][][];
            /** Max Speed */
            max_speed: number;
            metadata: components["schemas"]["SuperpositionMetadata"];
            /** Seed Count */
            seed_count: number;
            /** Seed Density Floor */
            seed_density_floor: number;
            /** Speed */
            speed: number[][];
        };
        /**
         * SuperpositionIsosurfacePayload
         * @description A |Psi|^2 isosurface at one instant.
         */
        SuperpositionIsosurfacePayload: {
            /** Captured Probability Mass */
            captured_probability_mass: number;
            /** Density Level */
            density_level: number;
            /** Extent Bohr */
            extent_bohr: number;
            /** Faces */
            faces: number[][];
            /** Finite Box Mass Variation Upper Bound */
            finite_box_mass_variation_upper_bound: number;
            /** Finite Box Tail Mass Upper Bound */
            finite_box_tail_mass_upper_bound: number;
            /** Finite Grid Aliasing Variation Lower Bound */
            finite_grid_aliasing_variation_lower_bound: number;
            /** Finite Grid Density Integral */
            finite_grid_density_integral: number;
            /** Finite Grid Mass Error Lower Bound */
            finite_grid_mass_error_lower_bound: number;
            /**
             * Finite Grid Mass Status
             * @enum {string}
             */
            finite_grid_mass_status: "no_error_above_tolerance_proven" | "phase_dependent_quadrature_error" | "time_invariant_quadrature_error" | "quadrature_error_at_reported_time";
            /** Finite Grid Phase Variation Bound */
            finite_grid_phase_variation_bound: number;
            /** Finite Grid Reporting Tolerance */
            finite_grid_reporting_tolerance: number;
            /** Grid Resolution */
            grid_resolution: number;
            /** Grid Spacing Bohr */
            grid_spacing_bohr: number;
            /**
             * Integration Rule
             * @default tensor_product_simpson
             */
            integration_rule: string;
            metadata: components["schemas"]["SuperpositionMetadata"];
            /** Normals */
            normals: number[][];
            /** Phase */
            phase: number[];
            /** Requested Probability Mass */
            requested_probability_mass: number;
            /** Vertices */
            vertices: number[][];
        };
        /**
         * SuperpositionMetadata
         * @description Metadata for a time-dependent superposition.
         *
         *     Deliberately not an ``OrbitalMetadata``: a superposition has no single
         *     ``(n, l, m)``, and forcing one would make the contract claim a state the
         *     asset is not showing. The coefficients and the time are part of the
         *     physical identity here, so they are required fields.
         */
        SuperpositionMetadata: {
            /** A Mu */
            a_mu: number;
            basis: components["schemas"]["BasisKind"];
            /** Color Semantics */
            color_semantics: string;
            /** Coordinate Convention */
            coordinate_convention: string;
            /** Energy Expectation Hartree */
            energy_expectation_hartree: number;
            /** Geometry Semantics */
            geometry_semantics: string;
            /** Is Stationary */
            is_stationary: boolean;
            /** Label */
            label: string;
            /**
             * Length Unit
             * @default bohr
             */
            length_unit: string;
            /**
             * Normalization
             * @default sum |c_k|^2 = 1 with orthonormal psi_k
             */
            normalization: string;
            observable: components["schemas"]["ObservableKind"];
            /** Reduced Mass Ratio */
            reduced_mass_ratio: number;
            /** References */
            references: string[];
            representation: components["schemas"]["RepresentationKind"];
            /** Spherical Harmonic Convention */
            spherical_harmonic_convention: string;
            /** Terms */
            terms: components["schemas"]["SuperpositionTermSpec"][];
            /** Time Au */
            time_au: number;
            /** Warnings */
            warnings?: string[];
            /** Z */
            z: number;
        };
        /**
         * SuperpositionSlicePayload
         * @description A plane section of a superposition's scalar field at one instant.
         *
         *     Separate from :class:`SlicePayload` for the same reason the isosurface pair
         *     is separate: a superposition has no single ``(n, l, m)``, so its metadata is
         *     a different type, and only the metadata differs.
         */
        SuperpositionSlicePayload: {
            /** Extent Bohr */
            extent_bohr: number;
            /**
             * Layout
             * @default row_major_v_rows_u_columns
             * @constant
             */
            layout: "row_major_v_rows_u_columns";
            /**
             * Length Unit
             * @default bohr
             */
            length_unit: string;
            /**
             * Masked Value Sentinel
             * @default 0
             */
            masked_value_sentinel: number;
            /** Max Amplitude On Plane */
            max_amplitude_on_plane: number;
            metadata: components["schemas"]["SuperpositionMetadata"];
            /** Normal */
            normal: number[];
            /** Origin Bohr */
            origin_bohr: number[];
            /** Phase Mask Amplitude Scale */
            phase_mask_amplitude_scale?: number | null;
            /** Phase Mask Amplitude Threshold */
            phase_mask_amplitude_threshold?: number | null;
            /** Phase Mask Numeric Floor */
            phase_mask_numeric_floor?: number | null;
            /** Phase Mask Relative Amplitude */
            phase_mask_relative_amplitude?: number | null;
            /** Phase Masked Fraction */
            phase_masked_fraction?: number | null;
            plane: components["schemas"]["PrincipalPlane"];
            /** Resolution */
            resolution: number;
            slice_observable: components["schemas"]["SliceObservable"];
            /** Spacing Bohr */
            spacing_bohr: number;
            /** U Axis */
            u_axis: number[];
            /** V Axis */
            v_axis: number[];
            /** Valid Mask */
            valid_mask?: boolean[] | null;
            /** Value Unit */
            value_unit: string;
            /** Values */
            values: number[];
        };
        /**
         * SuperpositionTermSpec
         * @description One eigenstate and its complex amplitude, JSON-serialisable.
         */
        SuperpositionTermSpec: {
            /**
             * Coefficient Imag
             * @default 0
             */
            coefficient_imag: number;
            /** Coefficient Real */
            coefficient_real: number;
            /** L */
            l: number;
            /** M */
            m: number;
            /** N */
            n: number;
        };
        /**
         * TwoDEvolutionPayload
         * @description Metadata, conservation ledger, and screen flux of ``GET /api/two-d/evolution``.
         */
        TwoDEvolutionPayload: {
            /** Absorbed Series */
            absorbed_series: number[];
            /** Backflow Ratio */
            backflow_ratio: number;
            /** Dt Au */
            dt_au: number;
            /** Energy0 Hartree */
            energy0_hartree: number;
            /** Energy Drift */
            energy_drift: number | null;
            /** Experiment */
            experiment: string;
            /** Field Request */
            field_request: string;
            grid: components["schemas"]["TwoDGridMeta"];
            /** Max Balance Error */
            max_balance_error: number;
            /** Mean X Bohr */
            mean_x_bohr: number[];
            /** Mean Y Bohr */
            mean_y_bohr: number[];
            /** Norm Series */
            norm_series: number[];
            overlay: components["schemas"]["TwoDGeometryOverlay"];
            /** Parameters */
            parameters: components["schemas"]["TwoDParameterValue"][];
            screen: components["schemas"]["TwoDScreenInterference"] | null;
            /** Sigma X Bohr */
            sigma_x_bohr: number[];
            /** Sigma Y Bohr */
            sigma_y_bohr: number[];
            /** Steps */
            steps: number;
            /** Times Au */
            times_au: number[];
            /** Title */
            title: string;
            units: components["schemas"]["TwoDUnits"];
            /** Warnings */
            warnings: components["schemas"]["TwoDWarning"][];
        };
        /**
         * TwoDExperiment
         * @description One entry of ``GET /api/two-d/catalog``.
         */
        TwoDExperiment: {
            /** Chapter */
            chapter: number;
            /** Frame Count */
            frame_count: number | null;
            /** Id */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "stationary" | "evolution";
            /** Parameters */
            parameters: components["schemas"]["TwoDParameter"][];
            /** State Count */
            state_count: number | null;
            /** Summary */
            summary: string;
            /** Title */
            title: string;
        };
        /**
         * TwoDGeometryOverlay
         * @description Optional geometric features drawn over the 2D density canvas (slits, disk barrier, screen).
         */
        TwoDGeometryOverlay: {
            /** Disk Center Xy Bohr */
            disk_center_xy_bohr: number[] | null;
            /** Disk Radius Bohr */
            disk_radius_bohr: number | null;
            /**
             * Kind
             * @enum {string}
             */
            kind: "none" | "double-slit" | "disk-barrier";
            /** Screen X Bohr */
            screen_x_bohr: number | null;
            /** Slit Centers Y Bohr */
            slit_centers_y_bohr: number[] | null;
            /** Slit Half Width Bohr */
            slit_half_width_bohr: number | null;
            /** Wall Thickness Bohr */
            wall_thickness_bohr: number | null;
            /** Wall X Bohr */
            wall_x_bohr: number | null;
        };
        /** TwoDGridMeta */
        TwoDGridMeta: {
            /** Cap Width Bohr */
            cap_width_bohr: number | null;
            /** Current Nx */
            current_nx: number;
            /** Current Ny */
            current_ny: number;
            /** Dx Bohr */
            dx_bohr: number;
            /** Dy Bohr */
            dy_bohr: number;
            /** Nx */
            nx: number;
            /** Ny */
            ny: number;
            /** X Max Bohr */
            x_max_bohr: number;
            /** X Min Bohr */
            x_min_bohr: number;
            /** Y Max Bohr */
            y_max_bohr: number;
            /** Y Min Bohr */
            y_min_bohr: number;
        };
        /** TwoDParameter */
        TwoDParameter: {
            /** Default */
            default: number | string;
            /** Id */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "number" | "choice";
            /** Label */
            label: string;
            /** Live Choices */
            live_choices: (number | string)[];
            /** Static Values */
            static_values: (number | string)[];
            /** Unit */
            unit: string | null;
        };
        /** TwoDParameterValue */
        TwoDParameterValue: {
            /** Id */
            id: string;
            /** Value */
            value: number | string;
        };
        /**
         * TwoDScreenInterference
         * @description Time-integrated flux on a 2D detector screen with single-slit classical comparison.
         */
        TwoDScreenInterference: {
            /** Double Slit Flux */
            double_slit_flux: number[];
            /** Fraunhofer Spacing Bohr */
            fraunhofer_spacing_bohr: number | null;
            /** Fringe Spacing Bohr */
            fringe_spacing_bohr: number | null;
            /** Interference Contrast */
            interference_contrast: number | null;
            /** Screen X Bohr */
            screen_x_bohr: number;
            /** Single Slit Sum Flux */
            single_slit_sum_flux: number[] | null;
            /** Visibility */
            visibility: number | null;
            /** Y Bohr */
            y_bohr: number[];
        };
        /**
         * TwoDStationaryPayload
         * @description Metadata payload of ``GET /api/two-d/stationary`` paired with ``/api/two-d/field``.
         */
        TwoDStationaryPayload: {
            /** Experiment */
            experiment: string;
            /** Field Request */
            field_request: string;
            grid: components["schemas"]["TwoDGridMeta"];
            /** Orthonormality Error */
            orthonormality_error: number;
            /** Parameters */
            parameters: components["schemas"]["TwoDParameterValue"][];
            /** States */
            states: components["schemas"]["TwoDStationaryState"][];
            /**
             * Symmetry Basis
             * @enum {string}
             */
            symmetry_basis: "angular_momentum" | "parity";
            /** Title */
            title: string;
            units: components["schemas"]["TwoDUnits"];
            /** Warnings */
            warnings: components["schemas"]["TwoDWarning"][];
        };
        /** TwoDStationaryState */
        TwoDStationaryState: {
            /** Energy Hartree */
            energy_hartree: number;
            /** Index */
            index: number;
            /** Label */
            label: string;
            /** Lz Expectation */
            lz_expectation: number;
            /** Parity X */
            parity_x: number | null;
            /** Parity Y */
            parity_y: number | null;
            /** Reference Energy Hartree */
            reference_energy_hartree: number | null;
        };
        /** TwoDUnits */
        TwoDUnits: {
            /**
             * Density
             * @default bohr^-2
             * @constant
             */
            density: "bohr^-2";
            /**
             * Energy
             * @default hartree
             * @constant
             */
            energy: "hartree";
            /**
             * Length
             * @default bohr
             * @constant
             */
            length: "bohr";
            /**
             * Particle
             * @default electron
             * @constant
             */
            particle: "electron";
            /**
             * Time
             * @default hbar/hartree
             * @constant
             */
            time: "hbar/hartree";
        };
        /** TwoDWarning */
        TwoDWarning: {
            /**
             * Id
             * @enum {string}
             */
            id: "cap_disabled" | "backflow" | "absorption_balance" | "energy_drift" | "degeneracy";
            /** Text */
            text: string;
        };
        /** ValidationError */
        ValidationError: {
            /** Context */
            ctx?: Record<string, never>;
            /** Input */
            input?: unknown;
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    root__get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: string;
                    };
                };
            };
        };
    };
    health_api_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: string;
                    };
                };
            };
        };
    };
    one_d_catalog_api_one_d_catalog_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OneDExperiment"][];
                };
            };
            /** @description 请求参数或数值计算被拒绝 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        detail: string;
                    };
                };
            };
        };
    };
    one_d_evolution_api_one_d_evolution_get: {
        parameters: {
            query?: {
                /** @description 实验 id（见 /api/one-d/catalog），查询串的第一个参数 */
                exp?: string | null;
                /** @description 无限深势阱的阱宽或势垒宽度（bohr） */
                width?: string | null;
                /** @description 网格间距 Δx（bohr），取目录中的可选值 */
                dx?: string | null;
                /** @description 谐振子角频率 ω（hartree） */
                omega?: string | null;
                /** @description 计算盒半宽 X（bohr） */
                box?: string | null;
                /** @description 阱深 V₀（hartree） */
                depth?: string | null;
                /** @description 有限深势阱半宽 a（bohr） */
                halfwidth?: string | null;
                /** @description 双势阱间隔 b（bohr） */
                sep?: string | null;
                /** @description 环的基：complex 或 real */
                basis?: string | null;
                /** @description 阱中叠加的能级：1、1-2 或 1-3 */
                states?: string | null;
                /** @description 载波波数 k₀（bohr⁻¹） */
                k?: string | null;
                /** @description 相干态初始位移 x₀（bohr） */
                x0?: string | null;
                /** @description 时间推进格式：crank-nicolson 或 split-operator */
                scheme?: string | null;
                /** @description 每帧时间步数 */
                substeps?: string | null;
                /** @description 势垒高度 V₀（hartree） */
                height?: string | null;
                /** @description 载波能量 ε₀ = k₀²/2（hartree） */
                energy?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OneDEvolutionPayload"];
                };
            };
            /** @description 请求参数或数值计算被拒绝 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        detail: string;
                    };
                };
            };
        };
    };
    one_d_stationary_api_one_d_stationary_get: {
        parameters: {
            query?: {
                /** @description 实验 id（见 /api/one-d/catalog），查询串的第一个参数 */
                exp?: string | null;
                /** @description 无限深势阱的阱宽或势垒宽度（bohr） */
                width?: string | null;
                /** @description 网格间距 Δx（bohr），取目录中的可选值 */
                dx?: string | null;
                /** @description 谐振子角频率 ω（hartree） */
                omega?: string | null;
                /** @description 计算盒半宽 X（bohr） */
                box?: string | null;
                /** @description 阱深 V₀（hartree） */
                depth?: string | null;
                /** @description 有限深势阱半宽 a（bohr） */
                halfwidth?: string | null;
                /** @description 双势阱间隔 b（bohr） */
                sep?: string | null;
                /** @description 环的基：complex 或 real */
                basis?: string | null;
                /** @description 阱中叠加的能级：1、1-2 或 1-3 */
                states?: string | null;
                /** @description 载波波数 k₀（bohr⁻¹） */
                k?: string | null;
                /** @description 相干态初始位移 x₀（bohr） */
                x0?: string | null;
                /** @description 时间推进格式：crank-nicolson 或 split-operator */
                scheme?: string | null;
                /** @description 每帧时间步数 */
                substeps?: string | null;
                /** @description 势垒高度 V₀（hartree） */
                height?: string | null;
                /** @description 载波能量 ε₀ = k₀²/2（hartree） */
                energy?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OneDStationaryPayload"];
                };
            };
            /** @description 请求参数或数值计算被拒绝 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        detail: string;
                    };
                };
            };
        };
    };
    orbital_catalog_api_orbitals_catalog_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: unknown;
                    }[];
                };
            };
        };
    };
    current_field_api_orbitals_current_field_get: {
        parameters: {
            query?: {
                n?: number;
                l?: number;
                m?: number;
                z?: number;
                basis?: components["schemas"]["BasisKind"];
                seed_count?: number;
                arc_step?: number | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CurrentFieldPayload"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    isosurface_api_orbitals_isosurface_get: {
        parameters: {
            query?: {
                n?: number;
                l?: number;
                m?: number;
                z?: number;
                basis?: components["schemas"]["BasisKind"];
                resolution?: number;
                probability_mass?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["IsosurfacePayload"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    metadata_api_orbitals_metadata_get: {
        parameters: {
            query?: {
                n?: number;
                l?: number;
                m?: number;
                z?: number;
                basis?: components["schemas"]["BasisKind"];
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["OrbitalMetadata"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    point_cloud_api_orbitals_point_cloud_get: {
        parameters: {
            query?: {
                n?: number;
                l?: number;
                m?: number;
                z?: number;
                basis?: components["schemas"]["BasisKind"];
                samples?: number;
                seed?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description QVPC/1 little-endian Float32 point-cloud payload */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/vnd.quviz.point-cloud": string;
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    orbital_slice_api_orbitals_slice_get: {
        parameters: {
            query?: {
                n?: number;
                l?: number;
                m?: number;
                z?: number;
                a_mu?: number;
                basis?: components["schemas"]["BasisKind"];
                plane?: components["schemas"]["PrincipalPlane"];
                observable?: components["schemas"]["SliceObservable"];
                resolution?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SlicePayload"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    radial_catalog_api_radial_catalog_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RadialExperiment"][];
                };
            };
            /** @description 请求参数或径向数值计算被拒绝 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        detail: string;
                    };
                };
            };
        };
    };
    radial_stationary_api_radial_stationary_get: {
        parameters: {
            query?: {
                /** @description 径向实验 id（见 /api/radial/catalog） */
                exp?: string | null;
                /** @description 核电荷 Z */
                z?: string | null;
                /** @description 角动量量子数 ℓ */
                ell?: string | null;
                /** @description Yukawa 屏蔽参数 μ（bohr⁻¹） */
                mu?: string | null;
                /** @description 球形势阱深度 V₀（hartree） */
                depth?: string | null;
                /** @description 球形势阱半径 a（bohr） */
                radius?: string | null;
                /** @description 径向截断半径 r_max（bohr） */
                rmax?: string | null;
                /** @description 径向网格内点数 N */
                points?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RadialStationaryPayload"];
                };
            };
            /** @description 请求参数或径向数值计算被拒绝 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        detail: string;
                    };
                };
            };
        };
    };
    superposition_catalog_api_superposition_catalog_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SuperpositionCatalogEntry"][];
                };
            };
        };
    };
    superposition_current_field_api_superposition_current_field_get: {
        parameters: {
            query?: {
                /** @description semicolon-separated terms 'n,l,m,re[,im]', e.g. '1,0,0,0.70710678;2,1,0,0.70710678' */
                terms?: string;
                time?: number;
                basis?: components["schemas"]["BasisKind"];
                z?: number;
                a_mu?: number;
                seed_count?: number;
                arc_step?: number | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SuperpositionCurrentPayload"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    superposition_isosurface_api_superposition_isosurface_get: {
        parameters: {
            query?: {
                /** @description semicolon-separated terms 'n,l,m,re[,im]', e.g. '1,0,0,0.70710678;2,1,0,0.70710678' */
                terms?: string;
                time?: number;
                basis?: components["schemas"]["BasisKind"];
                z?: number;
                a_mu?: number;
                resolution?: number;
                probability_mass?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SuperpositionIsosurfacePayload"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    superposition_slice_api_superposition_slice_get: {
        parameters: {
            query?: {
                /** @description semicolon-separated terms 'n,l,m,re[,im]', e.g. '1,0,0,0.70710678;2,1,0,0.70710678' */
                terms?: string;
                time?: number;
                basis?: components["schemas"]["BasisKind"];
                z?: number;
                a_mu?: number;
                plane?: components["schemas"]["PrincipalPlane"];
                observable?: components["schemas"]["SliceObservable"];
                resolution?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SuperpositionSlicePayload"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    two_d_catalog_api_two_d_catalog_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TwoDExperiment"][];
                };
            };
            /** @description 请求参数或二维数值计算被拒绝 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        detail: string;
                    };
                };
            };
        };
    };
    two_d_evolution_api_two_d_evolution_get: {
        parameters: {
            query?: {
                /** @description 二维实验 id（见 /api/two-d/catalog） */
                exp?: string | null;
                /** @description 二维谐振子频率比 ω_y/ω_x */
                ratio?: string | null;
                /** @description 二维简并基：angular-momentum 或 parity */
                basis?: string | null;
                /** @description 自由波包 x 方向波数 k_x（bohr⁻¹） */
                kx?: string | null;
                /** @description 自由波包 y 方向波数 k_y（bohr⁻¹） */
                ky?: string | null;
                /** @description 双缝中心间距 d（bohr） */
                sep?: string | null;
                /** @description 入射波数 k₀（bohr⁻¹） */
                k?: string | null;
                /** @description 复吸收边界开关：on 或 off */
                cap?: string | null;
                /** @description 圆形势垒高度 V₀（hartree） */
                height?: string | null;
                /** @description 圆形势垒半径 R（bohr） */
                radius?: string | null;
                /** @description 二维每轴格点数 N */
                grid?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TwoDEvolutionPayload"];
                };
            };
            /** @description 请求参数或二维数值计算被拒绝 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        detail: string;
                    };
                };
            };
        };
    };
    two_d_field_api_two_d_field_get: {
        parameters: {
            query?: {
                /** @description 二维实验 id（见 /api/two-d/catalog） */
                exp?: string | null;
                /** @description 二维谐振子频率比 ω_y/ω_x */
                ratio?: string | null;
                /** @description 二维简并基：angular-momentum 或 parity */
                basis?: string | null;
                /** @description 自由波包 x 方向波数 k_x（bohr⁻¹） */
                kx?: string | null;
                /** @description 自由波包 y 方向波数 k_y（bohr⁻¹） */
                ky?: string | null;
                /** @description 双缝中心间距 d（bohr） */
                sep?: string | null;
                /** @description 入射波数 k₀（bohr⁻¹） */
                k?: string | null;
                /** @description 复吸收边界开关：on 或 off */
                cap?: string | null;
                /** @description 圆形势垒高度 V₀（hartree） */
                height?: string | null;
                /** @description 圆形势垒半径 R（bohr） */
                radius?: string | null;
                /** @description 二维每轴格点数 N */
                grid?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description QV2D/1 紧凑二进制二维概率密度、相位与概率流场 */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/vnd.quviz.field-2d": string;
                };
            };
            /** @description 请求参数或二维数值计算被拒绝 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        detail: string;
                    };
                };
            };
        };
    };
    two_d_stationary_api_two_d_stationary_get: {
        parameters: {
            query?: {
                /** @description 二维实验 id（见 /api/two-d/catalog） */
                exp?: string | null;
                /** @description 二维谐振子频率比 ω_y/ω_x */
                ratio?: string | null;
                /** @description 二维简并基：angular-momentum 或 parity */
                basis?: string | null;
                /** @description 自由波包 x 方向波数 k_x（bohr⁻¹） */
                kx?: string | null;
                /** @description 自由波包 y 方向波数 k_y（bohr⁻¹） */
                ky?: string | null;
                /** @description 双缝中心间距 d（bohr） */
                sep?: string | null;
                /** @description 入射波数 k₀（bohr⁻¹） */
                k?: string | null;
                /** @description 复吸收边界开关：on 或 off */
                cap?: string | null;
                /** @description 圆形势垒高度 V₀（hartree） */
                height?: string | null;
                /** @description 圆形势垒半径 R（bohr） */
                radius?: string | null;
                /** @description 二维每轴格点数 N */
                grid?: string | null;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TwoDStationaryPayload"];
                };
            };
            /** @description 请求参数或二维数值计算被拒绝 */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        detail: string;
                    };
                };
            };
        };
    };
}
