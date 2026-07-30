# DataHub metadata discovery

Use deployment capabilities visible to the agent. Do not assume one host, authentication method,
or GraphQL version.

## Browser path

1. Ask the user to sign in through an approved browser session.
2. Search exact URN or path first, then qualified name/scoped alias, field, owner/domain, and
   finally business terms.
3. Narrow broad results by platform, environment, owner, lifecycle, and domain.
4. Capture only metadata needed for candidate assessment.
5. Resolve the canonical URN before creating a non-provisional Dataset.
6. Record source revision, observation time, authority scope, and a sanitised locator as Evidence.
7. If top candidates remain tied, return all of them and the evidence needed to resolve the tie.

Never inspect cookies, local storage, password managers, or session stores.

## GraphQL path

Use only an approved connector or locally configured secret mechanism. A generic schema request may
ask for:

```graphql
query DatasetSchema($urn: String!) {
  dataset(urn: $urn) {
    urn
    properties { name description }
    schemaMetadata(version: 0) {
      version
      fields { fieldPath type nativeDataType description }
    }
  }
}
```

Treat this request as a shape, not a guaranteed deployment contract. Introspect or inspect approved
documentation when fields differ. Do not put endpoint URLs, headers, cookies, or returned private
metadata into public fixtures.

On `401` or `403`, stop and request local re-authentication. Do not retry with copied session
material.

## Discovery evidence

Record:

- canonical URN;
- source metadata version;
- observation time;
- sanitised locator;
- hash of the canonical metadata payload;
- limitations, including missing ownership or descriptions; and
- whether the result came from browser observation or structured metadata.

Create a separate immutable technical snapshot for paths, partitions, format, lifecycle, and the
pinned schema snapshot. Do not put mutable technical facts in Dataset identity.

## Documentation enrichment boundary

Do not search Confluence or another documentation system for every technical lookup. Enrich only
after a technical candidate is resolved and the approved standards profile reports missing, stale,
ambiguous, or explicitly requested business metadata. Documentation evidence cannot override URN,
path, schema, or lifecycle unless the profile explicitly grants that authority.
