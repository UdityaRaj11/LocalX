# LOCALX 5-DAY MVP PLAN (ASD-STE100)

**Document Version:** 1.0  
**Date:** 4 December 2026  
**Target Launch Date:** 9 December 2026  
**Target City:** Jamshedpur, Jharkhand  

---

## 1. Pilot Recommendations and Scope

### 1.1 Recommended Launch Locality
Launch the pilot in Jamshedpur pincode cluster **831001** (Bistupur and Sakchi) and **831005** (Kadma and Sonari).

These adjacent areas provide:
- High residential apartment density.
- Short travel distances (under 5 km) for professionals.
- High smartphone and UPI usage among households.

### 1.2 Initial Service Categories
Support only two categories in the MVP:
- Electricians.
- Plumbers.

> **NOTE:** Do not include maids, carpenters, or appliance repair in Day 1 code. Add new categories only after the first two categories reach steady completion rates.

### 1.3 Team and Constraints
- One founder builds the software with AI coding assistance.
- The startup operates with bootstrapped funds.
- The launch target is 5 days from 4 December 2026.

---

## 2. MVP Scope Decisions

### 2.1 Features in Day 5 Software
Build and deploy these core features:
- One shared Flutter codebase with two role modes: Customer mode and Professional mode.
- Direct Android APK installation file for pilot distribution.
- Phone number login with One-Time Password (OTP).
- Text-based customer request form with optional image upload (maximum 3 photos per request).
- Text-based Large Language Model (LLM) intake that classifies the category, writes a clear job summary, and estimates an Indian Rupee (INR) price range.
- Open job broadcast to verified professionals in the target pincode cluster.
- Atomic "first valid acceptance wins" booking assignment in PostgreSQL.
- Simplified booking states: `Submitted`, `Broadcasting`, `Accepted`, `Arrived`, `In Progress`, `Completed`, `Cancelled`.
- Direct phone call and WhatsApp buttons between the customer and the assigned professional after acceptance.
- Basic operator admin page to approve professionals and monitor active bookings.

### 2.2 Manual Founder Operations
Perform these tasks manually for the first 30 pilot bookings:
- Verify government identity documents for every professional in person or on WhatsApp.
- Conduct a 10-minute technical and safety interview with every professional.
- Handle customer complaints, cancellations, and disputes by phone.

### 2.3 Features Deferred After Launch
Exclude these features from the 5-day build:
- Google Play Store public listing (start account verification and 14-day closed testing in parallel).
- Razorpay or Cashfree gateway integration (start merchant KYC in parallel).
- Voice and video AI request intake.
- Scheduled multi-professional quotation bidding.
- Automated AI conversational skill interviews.
- Masked phone call routing.
- Subscriptions, maintenance plans, and loyalty rewards.

---

## 3. Recommended Payment and Commission Model

### 3.1 Phase 1: Bookings 1 to 30 (Days 1 to 14)
- Charge **0% platform commission**.
- The customer pays the professional directly by UPI or cash after job completion.
- The professional taps `Confirm Payment` inside the app to close the booking.
- Set a clear standard inspection fee range (for example, INR 149 to INR 199) when the job requires on-site inspection.

> **NOTE:** Zero commission accelerates supply acquisition and prevents payment gateway delays during launch week.

### 3.2 Phase 2: Post-KYC Operations (After Day 14)
- Enable in-app Razorpay UPI checkout once merchant KYC approval completes.
- Introduce a **10% platform commission** on completed bookings, or a prepaid professional lead-credit balance settled weekly.

---

## 4. MVP Technology Architecture

Keep the architecture as one modular monolith:

- **Mobile Application:** Flutter (single Android codebase, distributed as a signed APK via Firebase App Distribution or a direct download link).
- **Backend API:** Python with FastAPI.
- **Database:** PostgreSQL (use one conditional `UPDATE` statement with `WHERE status = 'BROADCASTING'` for atomic booking acceptance).
- **Push Alerts:** Firebase Cloud Messaging (FCM) for instant job notifications.
- **AI Intake:** Single LLM API call with structured JSON output and a Jamshedpur rate-card prompt.
- **Media Storage:** Cloud object storage (Firebase Storage, AWS S3, or Cloudflare R2) for customer issue photos.
- **Operator Panel:** FastAPI server-rendered HTML page or minimal React page with password protection.

---

## 5. Five-Day Execution Plan

### Day 1: Core Backend, Database, and Auth
1. Create the PostgreSQL database schema (`users`, `professionals`, `requests`, `bookings`, `booking_events`).
2. Build FastAPI authentication endpoints for phone OTP login.
3. Build professional profile endpoints (`category`, `pincode_cluster`, `is_verified`, `is_available`).
4. Initialize the Flutter project with Customer mode and Professional mode screens.
5. Submit Google Play Console registration and Razorpay merchant KYC applications in parallel.

### Day 2: AI Request Intake and Media Upload
1. Define a fixed Jamshedpur rate card for common electrician and plumber tasks in INR.
2. Build the FastAPI endpoint `POST /requests/analyze`.
3. Send the customer text description and rate card to the LLM to return the category, structured summary, and price range.
4. Build the photo upload endpoint (limit each request to 3 compressed images).
5. Build the Flutter customer flow: write problem text, attach optional photos, review the AI price range, and tap `Submit Request`.

### Day 3: Job Broadcast and Atomic Acceptance
1. Build the broadcast query in FastAPI to find professionals who match `category`, `pincode_cluster`, `is_verified = true`, and `is_available = true`.
2. Send FCM push notifications with job summary, locality, and price range to all matched professionals.
3. Build the atomic accept endpoint `POST /bookings/{id}/accept`.
4. Execute one conditional SQL update (`SET status = 'ACCEPTED', professional_id = :pro_id WHERE id = :id AND status = 'BROADCASTING'`).
5. Return status `200 OK` to the winning professional and `409 Conflict` to all other professionals.
6. Build the Professional job feed and single-tap `Accept Job` screen in Flutter.

### Day 4: Booking Lifecycle, Admin Page, and APK Build
1. Implement booking status transitions (`Accepted`, `Arrived`, `In Progress`, `Completed`, `Cancelled`) and record each timestamp in `booking_events`.
2. Add a post-completion screen where the customer submits a 1-to-5 star rating and short feedback.
3. Build the operator admin page to toggle `is_verified`, view active broadcasts, and reassign stalled requests.
4. Compile the signed Android release APK and test the full booking loop on two physical Android phones.

### Day 5: Supply Onboarding and Controlled Launch
1. Visit Bistupur, Sakchi, Kadma, and Sonari to recruit 10 to 15 electricians and plumbers.
2. Conduct a 10-minute manual skill and safety check, verify identity documents, and install the APK on each professional's phone.
3. Run 3 live end-to-end test bookings to confirm push notification delivery and atomic lock behavior.
4. Share the customer APK link (and a simple WhatsApp backup intake number) with 20 to 30 local households to start real bookings.

---

## 6. Pilot Success Criteria (Days 6 to 19)

Measure these five metrics during the first 14 days after launch:

| Metric | Target Threshold |
|---|---|
| Verified active professionals | Minimum 15 (8 electricians, 7 plumbers) |
| Median time to acceptance | Under 5 minutes |
| Request acceptance rate | Minimum 80% of submitted requests |
| Booking completion rate | Minimum 85% of accepted bookings |
| Average customer rating | Minimum 4.2 out of 5.0 |

---

## 7. Pilot Risks and Controls

| Risk | Control Action |
|---|---|
| Professionals miss push notifications | Send a WhatsApp alert or operator phone call if no professional accepts within 3 minutes. |
| Customer disputes the AI price estimate | Display the price as an estimate range. Require customer approval before extra work starts. |
| Low initial demand in one pincode | Start customer outreach in dense apartment complexes inside `831001` and `831005`. |
| Unqualified professional accepts a job | Verify ID documents and conduct manual safety interviews before setting `is_verified = true`. |
| Two professionals accept the same job | Lock the booking row in PostgreSQL with one atomic conditional update. |
