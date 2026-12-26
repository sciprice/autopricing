# Real-world datasets

This page lists the public datasets considered for AutoPricing benchmarks, and what their
owners allow. One of them, Online Retail II, is used in the
[first benchmark on real sales](reports/2026-12-online-retail.md). No dataset is stored in the
repository.
The full record is in
[`benchmarks/datasets/catalog.yml`](https://github.com/sciprice/autopricing/blob/main/benchmarks/datasets/catalog.yml).

<!-- catalog:start -->
| Dataset | Terms | Commercial | Sharing |
| --- | --- | --- | --- |
| [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) | [CC-BY-4.0](https://archive.ics.uci.edu/dataset/502/online+retail+ii) | Yes | Yes |
| [Dominick's Finer Foods](https://www.chicagobooth.edu/research/kilts/research-data/dominicks) | [Restricted](https://www.chicagobooth.edu/research/kilts/research-data/dominicks) | No | Not stated |
| [M5 Forecasting Accuracy](https://www.kaggle.com/competitions/m5-forecasting-accuracy/data) | [Restricted](https://www.kaggle.com/competitions/m5-forecasting-accuracy/rules) | No | No |
| [Breakfast at the Frat](https://www.dunnhumby.com/source-files/) | [Restricted](https://www.dunnhumby.com/terms-and-conditions/) | No | No |
| [The Complete Journey](https://www.dunnhumby.com/source-files/) | [Restricted](https://www.dunnhumby.com/terms-and-conditions/) | No | No |
| [PyBLP cereal example](https://pyblp.readthedocs.io/en/stable/_api/pyblp.data.html) | [Not stated](https://github.com/jeffgortmaker/pyblp/blob/master/LICENSE.txt) | Not stated | Not stated |
<!-- catalog:end -->

*Commercial* and *Sharing* say whether the owner allows commercial use and passing on copies.
Only Online Retail II can be downloaded by a script. You get the others yourself. The catalog
records when each owner's terms were checked.

This is a summary and not legal advice. Terms can change, so read the owner's page before you
use a dataset.

## What the review found

- **Only Online Retail II has an open license.** It is used in the first benchmark.
- **Online Retail II needs care before use.** Its two sheets repeat the same nine days, from
  2010-12-01 to 2010-12-09, so adding them together counts 22,523 rows twice. The catalog lists
  this and the other cleaning steps.
- **None can show a causal price response by itself.** Dominick's owner reports randomized
  price experiments, but the data manual describes no variable that identifies them. For every
  other sales dataset, no price randomization is described.
- **Only Dominick's has costs.** They are average acquisition costs, which lag the cost of
  buying the item again. Contribution cannot be measured on the others.
- **The PyBLP cereal data cannot be used now.** They are fake market shares and not units per
  period.

## How to get a dataset

1. Read the terms, and check that they allow your use. Accept them yourself where the owner
   asks. AutoPricing never does this for you.
2. Follow `acquisition.instructions` in the catalog.
3. Keep the files outside the repository, or in `benchmark-data/`, which Git ignores.
4. Record the hash of each file, so that others can check that they have the same one:

    ```sh
    python -c "import hashlib, sys; print(hashlib.file_digest(open(sys.argv[1], 'rb'), 'sha256').hexdigest())" FILE
    ```

Where terms rule out commercial use or require academic research, decide whether they allow your
use before you publish results.

## Rules for the catalog

- **You supply restricted files.** A dataset can be downloaded automatically only if it has a
  named license that allows commercial use and redistribution, needs no agreement, and has a URL
  and hash for every file. The catalog's schema enforces this.
- **Say what is unknown.** A missing hash needs a reason, and terms that the owner does not state
  are listed as not stated.
- **Check terms at the owner's page**, and update the date when you do.
- **Results on this data are observational.** They can show predictive accuracy, not the effect
  of changing a price. See the [methodology](methodology.md).

To propose a dataset, add an entry to the catalog, update the table on this page and run
`uv run --locked pytest benchmarks/tests/test_datasets.py`.
