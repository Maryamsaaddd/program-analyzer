# Static Program Analyzer

A static program analysis tool for C++ and Java. It parses source code, builds an intermediate representation (IR) and control flow graphs (CFGs), performs static analyses, and visualizes analysis results.

## 1. Project Overview

The project implements a Static Program Analyzer for studying program behavior without executing the analyzed program.

It supports:
- C++ source-code analysis.
- Java source-code analysis.
- Intermediate Representation (IR) generation.
- Control Flow Graph (CFG) construction.
- Data-flow analyses.
- Pointer and reference analyses.
- Detection of potential programming issues.
- Graphical visualization of CFGs and analysis findings.

## 2. Implemented Analyses

The analyzer supports different analyses depending on the source language.

### 2.1 Data-Flow Analyses

| Analysis | Description |
|---|---|
| Reaching Definitions | Identifies definitions that may reach each program point. |
| Live Variables | Identifies variables whose current values may be used in the future. |
| Available Expressions | Identifies expressions already computed and still valid at a program point. |
| Very Busy Expressions | Identifies expressions that will be evaluated on every possible future path before their operands change. |

### 2.2 C++ Analyses

| Analysis | Description |
|---|---|
| Pointer Analysis | Tracks pointer relationships and points-to information. |
| Andersen Pointer Analysis | Performs inclusion-based, flow-insensitive pointer analysis. |
| Null Dereference | Detects potential or definite null-pointer dereferences. |
| Dead Code | Identifies dead stores and unused computations. |
| Redundant Definitions | Identifies definitions overwritten before their values are used. |
| Uninitialized Variables | Detects uses of variables that may not have been initialized. |
| Dangling Pointer | Detects supported cases of pointers referring to expired local storage. |

### 2.3 Java Analyses

Java supports the four data-flow analyses listed above, together with:

| Analysis | Description |
|---|---|
| Dead Code | Identifies dead stores and unused computations. |
| Redundant Definitions | Identifies definitions overwritten before their values are used. |
| Uninitialized Variables | Detects supported cases of uninitialized-variable usage. |
| Java Reference Analysis | Tracks object references and possible aliases. |
| Java Null Dereference | Detects definite and possible null dereferences. |

**Note:** C++-specific pointer analyses are not available for Java. Java reference and null-dereference analyses are implemented separately.

## 3. Project Architecture

The project is organized into the following main components:

- `parsers/` — Parses C++ and Java source code and generates the shared IR.
- `cfg/` — Constructs Control Flow Graphs from the intermediate representation.
- `analyses/` — Contains the implemented static-analysis algorithms.
- `visualization/` — Generates CFG visualizations and highlights analysis findings.
- `samples/` — Contains sample C++ and Java programs.
- `tests/` — Contains automated tests for parsers, CFG construction, and analyses.
- `output/` — Stores generated analysis results and visualizations.
- `app.py` — Main command-line entry point.

## 4. Analysis Details

### 4.1 Reaching Definitions

A forward may analysis that determines which variable definitions can reach each program point without being overwritten.

Equations:

IN[n] = Union OUT[p], for all predecessors p of n

OUT[n] = GEN[n] ∪ (IN[n] - KILL[n])

### 4.2 Live Variables

A backward may analysis that determines whether a variable's current value may be used in the future.

Equations:

OUT[n] = Union IN[s], for all successors s of n

IN[n] = USE[n] ∪ (OUT[n] - DEF[n])

### 4.3 Available Expressions

A forward must analysis that identifies expressions already computed whose operands have not subsequently changed.

Equations:

IN[n] = Intersection OUT[p], for all predecessors p of n

OUT[n] = GEN[n] ∪ (IN[n] - KILL[n])

### 4.4 Very Busy Expressions

A backward must analysis that identifies expressions guaranteed to be evaluated in the future before any of their operands change.

Equations:

OUT[n] = Intersection IN[s], for all successors s of n

IN[n] = GEN[n] ∪ (OUT[n] - KILL[n])

### 4.5 Pointer and Reference Analyses

The C++ flow-sensitive pointer analysis tracks possible pointer targets across program points. It supports address assignments, pointer copies, null assignments, branches, loops, and selected interprocedural parameter propagation.

Andersen Pointer Analysis uses an inclusion-based, flow-insensitive approach to compute points-to relationships.

Java Reference Analysis tracks object references and possible aliases using a flow-sensitive intraprocedural analysis.

### 4.6 Program Issue Detection

The analyzer also implements:
- Null Dereference: detects supported definite and possible null-pointer dereferences.
- Java Null Dereference: detects supported definite and possible null-reference dereferences.
- Dead Code: identifies supported dead stores and unused computations.
- Redundant Definitions: identifies definitions overwritten before their values are used.
- Uninitialized Variables: detects supported uses of variables that may not have been initialized.
- Dangling Pointer: detects supported cases of pointers referring to expired local storage.


## 5. Requirements

- Python 3
- libclang 18.1.1
- javalang 0.13.0
- Graphviz Python package 0.21
- Graphviz system executable (dot)

Python dependencies are listed in requirements.txt.

## 6. Installation

Clone the repository and enter its directory:

    git clone <repository-url>
    cd program-analyzer

Create and activate a virtual environment:

    python3 -m venv venv
    source venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

On macOS, install Graphviz using Homebrew:

    brew install graphviz

Verify Graphviz:

    dot -V


## 7. Running the Analyzer

The main application is app.py.

Run all supported analyses on a C++ file:

    python app.py samples/cpp/test.cpp --analysis all

Run all supported analyses on a Java file:

    python app.py samples/java/Test.java --analysis all

Run one specific analysis:

    python app.py samples/cpp/test.cpp --analysis reaching_definitions

Run Java null-dereference analysis:

    python app.py samples/java/Test.java --analysis java_null_dereference

Choose a custom output directory:

    python app.py samples/cpp/test.cpp --analysis all --output output/my_results

Skip visualization:

    python app.py samples/cpp/test.cpp --analysis all --no-visualization

Display available arguments:

    python app.py --help

### Available Analysis Names

- reaching_definitions
- live_variables
- available_expressions
- very_busy_expressions
- pointer_analysis
- andersen_pointer_analysis
- null_dereference
- dead_code
- redundant_definitions
- uninitialized_variables
- dangling_pointer
- java_reference_analysis
- java_null_dereference
- all

The application selects the supported analyses according to the input language. C++-specific pointer analyses are skipped for Java.


## 8. Generated Output

The analyzer saves its results in the selected output directory.

Typical generated files include:

- ir.json: extracted intermediate representation.
- cfg.json: generated control flow graph information.
- call_graph.json: function call graph information.
- analysis_results.json: results of the executed analyses.
- cfg/: standard control flow graph images.
- analysis/: analysis-specific visualizations.

The exact generated analyses and visualizations depend on the input language and selected options.

## 9. Testing

The project contains automated tests covering parsers, CFG construction, and individual analyses.

Run the complete test suite:

    python -m unittest discover -s tests -v

The test suite includes coverage for C++ and Java parsing, data-flow analyses, pointer and reference analysis, null dereference detection, and other supported checks.

## 10. Current Limitations

- The analyzer supports selected C++ and Java language constructs, not every feature of either language.
- Pointer and reference analyses use approximations and do not model every possible memory operation.
- Java reference analysis has limitations involving fields, arrays, method return values, and interprocedural aliases.
- Null-dereference detection is limited to supported expression and control-flow patterns.
- Dead-code and redundant-definition findings depend on the information represented in the intermediate representation.
- Interprocedural capabilities are limited and should not be interpreted as complete whole-program analysis.

## 11. Project Goal

The goal is to provide a modular framework for understanding how static analysis works: parsing source code, constructing intermediate representations and control flow graphs, applying data-flow and pointer-analysis algorithms, identifying potential programming issues, and visualizing the results without executing the analyzed program.
