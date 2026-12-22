// infobox.js — infobox field labels and groups (statically imported by the infobox plugin).
// TODO(BRH19/BRH58): FIELD_LABELS must cover every displayed field in this library's
// local/template/<type>-schema.md, labelled for its own domain. Generic fields only for now.
export const FIELD_LABELS = { label: 'label', description: 'description' };
export const INFOBOX_SKIP = new Set(['id', 'type', 'quality', 'tags', 'coords', 'aliases']);
export const FIELD_GROUPS = [{ label: 'Basic', fields: ['label', 'description'] }];
