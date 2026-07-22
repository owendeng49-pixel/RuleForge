# Accessibility

RuleForge targets WCAG 2.2 AA practices for the implemented interface.

## Implemented

- skip link to the main workspace;
- semantic header, navigation, aside, main, sections, tables, forms, and native dialogs;
- tab pattern with `role="tab"`, `aria-selected`, associated tab panels, and arrow/Home/End keyboard support;
- visible focus indicators using `:focus-visible`;
- live regions for save status and toast messages;
- form labels for every primary control;
- descriptive button labels for destructive and icon-only actions;
- keyboard-operable project navigation and rule editing;
- dark and light themes with strong text/background contrast;
- no meaning conveyed only by color;
- `prefers-reduced-motion` handling;
- responsive layouts down to 320 CSS pixels;
- screen-reader-only labels for action columns;
- native HTML validation for required fields and field-name patterns.

## Known limitation

The visual logic map is a supplementary summary, not the only editor. The complete rule editor is form-based and keyboard operable. This avoids making a drag-only canvas the sole way to use the product.

## Verification

Run the frontend contract tests:

```bash
pytest tests/test_ui_contract.py
```

Before submission, also run browser accessibility audits with Lighthouse or axe and record any remaining issues in the repository.
