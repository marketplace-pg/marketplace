# Product requirements and module plan

## Product 1: PNG National Business Activities Master Database
Purpose: a maintainable reference dataset for classifying PNG business activity and powering industry-specific applications.

### Functional requirements
- Sector, category and activity hierarchy.
- Stable internal identifiers and parent-child relationships.
- Province reference list.
- CSV import/export.
- API access and search.
- Versioning and source provenance (production enhancement).
- Administrative review and publication workflow (production enhancement).
- Mapping to official PNGSIC/ISIC codes only after authoritative validation.

### Suggested additional production tables
- districts, LLGs, wards and locality references.
- classification_versions, classification_sources, classification_mappings.
- regulatory_authorities, licences, permits and activity_requirements.
- products, services, business_entities and business_locations.
- activity_change_requests and approval_history.

## Product 2: BOXION
Marketplace participants: buyers, sellers, manufacturers, wholesalers, distributors, service providers and administrators.

### Seller journey
Register -> create business profile -> submit verification information -> create storefront -> publish listings -> receive enquiries/RFQs -> issue quotations -> accept orders -> update fulfilment -> receive reviews.

### Buyer journey
Register -> search/filter -> inspect listing -> contact seller -> request quotation -> compare offers -> place order -> follow order status -> review seller.

### Platform operations
- Listing moderation and seller verification.
- Marketplace terms, prohibited goods and complaint handling.
- Order status and audit history.
- Payment provider adapter (not connected in this kit).
- Logistics carrier adapter (not connected in this kit).
- Seller performance and marketplace analytics.
- Support ticketing and dispute resolution (production enhancement).

## Monetisation options
- Free/basic seller accounts with paid premium storefronts.
- Sponsored listings and advertising.
- Subscription tiers for wholesalers and enterprise sellers.
- Optional lead/RFQ credits.
- Value-added analytics and inventory tools.
- Transaction fees only after legal, payment-provider and consumer-protection review.

## Release stages
1. Local development prototype (this kit).
2. Closed pilot with invited PNG businesses.
3. Payment and logistics partner integrations.
4. Security, privacy, consumer protection and legal review.
5. Public launch and operational support.
