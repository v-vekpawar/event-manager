document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const heroWrapper = document.getElementById('heroWrapper');
    const trendingRow = document.getElementById('trendingRow');
    const weekendGrid = document.getElementById('weekendGrid');
    const discoverGrid = document.getElementById('discoverGrid');
    const modal = document.getElementById('ticketModal');
    const categoriesDropdown = document.getElementById('categoriesDropdown');
    const globalSearch = document.getElementById('globalSearch');

    // State
    let allEvents = [];
    let currentCategory = 'all';

    // Initial Load
    fetchEvents();

    async function fetchEvents() {
        try {
            // Fetch featured events (one per category)
            const featuredRes = await fetch('/api/events/featured');
            const featuredEvents = await featuredRes.json();

            // Fetch all events
            const allRes = await fetch('/api/events');
            allEvents = await allRes.json();

            // Fetch weekend events
            const weekendRes = await fetch('/api/events?weekend=true');
            const weekendEvents = await weekendRes.json();

            // Render sections
            renderHero(featuredEvents);
            renderTrending(allEvents.slice(0, 8)); // Top 8 trending
            renderSection(weekendEvents.length > 0 ? weekendEvents.slice(0, 6) : allEvents.slice(0, 6), weekendGrid);
            renderSection(allEvents.slice(0, 8), discoverGrid); // 2 rows x 4 columns = 8 events

            initSwiper();

        } catch (e) {
            console.error('Error fetching events:', e);
        }
    }

    function renderHero(events) {
        heroWrapper.innerHTML = '';
        if (events.length === 0) {
            heroWrapper.innerHTML = '<div class="swiper-slide skeleton-slide"></div>';
            return;
        }

        events.forEach(e => {
            const slide = document.createElement('div');
            slide.className = 'swiper-slide';
            slide.style.backgroundImage = `url('${e.image_url || "https://images.unsplash.com/photo-1492684223066-81342ee5ff30"}')`;
            slide.innerHTML = `
                <div class="slide-overlay">
                    <span class="hero-tag">${e.category || 'Featured'}</span>
                    <h1 class="hero-title">${e.title}</h1>
                    <div class="hero-meta">
                        <span><i class="fa-regular fa-calendar"></i> ${new Date(e.start_date).toLocaleDateString()}</span>
                        <span><i class="fa-solid fa-map-pin"></i> ${e.location}</span>
                    </div>
                    <a href="#" class="btn-hero" onclick="openModal('${e.id}')">Get Tickets <i class="fa-solid fa-arrow-right"></i></a>
                </div>
            `;
            heroWrapper.appendChild(slide);
        });
    }

    function renderTrending(events) {
        trendingRow.innerHTML = '';
        events.forEach(e => {
            const card = createCard(e);
            trendingRow.appendChild(card);
        });
    }

    function renderSection(events, container) {
        container.innerHTML = '';
        if (events.length === 0) {
            container.innerHTML = '<p style="text-align:center; padding:2rem; color:#888;">No events found for this selection.</p>';
            return;
        }
        events.forEach(e => {
            const card = createCard(e);
            container.appendChild(card);
        });
    }

    function createCard(e) {
        const div = document.createElement('div');
        div.className = 'card-ver';
        div.onclick = () => openModal(e.id);
        div.innerHTML = `
            <img src="${e.image_url || 'https://images.unsplash.com/photo-1514525253440-b393452e3383'}" class="card-img" loading="lazy">
            <div class="card-body">
                <span class="card-cat">${e.category || 'General'}</span>
                <h3 class="card-title">${e.title}</h3>
                <div class="card-date">
                    <i class="fa-regular fa-calendar"></i> ${new Date(e.start_date).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}
                </div>
            </div>
        `;
        return div;
    }

    function initSwiper() {
        new Swiper(".heroSwiper", {
            spaceBetween: 30,
            effect: "fade",
            pagination: { el: ".swiper-pagination", clickable: true },
            autoplay: { delay: 4000, disableOnInteraction: false },
        });
    }

    // Explicitly expose openModal to global scope for inline onclicks
    window.openModal = async (eventId) => {
        const event = allEvents.find(x => x.id == eventId);
        if (!event) {
            // Refetch if not in cache
            const res = await fetch('/api/events');
            allEvents = await res.json();
            const evt = allEvents.find(x => x.id == eventId);
            if (!evt) return;
            showModal(evt);
        } else {
            showModal(event);
        }
    };

    function showModal(event) {
        document.getElementById('modalImg').style.backgroundImage = `url('${event.image_url}')`;
        document.getElementById('modalCategory').textContent = event.category || 'Event';
        document.getElementById('modalEventTitle').textContent = event.title;
        document.getElementById('modalDate').textContent = new Date(event.start_date).toLocaleString();
        document.getElementById('modalLocation').textContent = event.location;
        document.getElementById('modalEventId').value = event.id;

        modal.style.display = 'flex';

        // Track user interest (if logged in)
        trackUserInterest(event.id);
    }

    // Track user interest
    async function trackUserInterest(eventId) {
        try {
            await fetch(`/api/user/interests/${eventId}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' }
            });
        } catch (e) {
            // Silently fail if user is not logged in
            console.log('Interest tracking skipped (user not logged in)');
        }
    }

    // Modal Close
    const closeBtn = document.querySelector('.close-modal');
    closeBtn.onclick = () => modal.style.display = 'none';
    window.onclick = (e) => { if (e.target == modal) modal.style.display = 'none'; };

    // Form
    const form = document.getElementById('leadForm');
    form.onsubmit = async (e) => {
        e.preventDefault();
        const btn = form.querySelector('button');
        btn.innerText = 'Processing...';

        try {
            const payload = {
                email: document.getElementById('userEmail').value,
                event_id: document.getElementById('modalEventId').value,
                consent: document.getElementById('consent').checked
            };

            const res = await fetch('/api/leads', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await res.json();
            if (data.redirect_url) {
                window.open(data.redirect_url, '_blank');
                modal.style.display = 'none';
            }
        } catch (err) {
            alert('Error submitting form');
        } finally {
            btn.innerHTML = 'GET TICKETS <i class="fa-solid fa-ticket-alt"></i>';
        }
    }

    // Navigation - Categories button shows dropdown
    document.querySelectorAll('.nav-links a').forEach(link => {
        link.addEventListener('click', (e) => {
            e.preventDefault();

            const text = link.textContent.trim();

            if (text === 'Categories') {
                // Toggle categories dropdown
                if (categoriesDropdown.style.display === 'none' || !categoriesDropdown.style.display) {
                    categoriesDropdown.style.display = 'block';
                } else {
                    categoriesDropdown.style.display = 'none';
                }
            } else if (text === 'Discover') {
                // Close dropdown and scroll to top
                categoriesDropdown.style.display = 'none';
                window.scrollTo({ top: 0, behavior: 'smooth' });
            }
        });
    });

    // Close categories dropdown when clicking outside
    document.addEventListener('click', (e) => {
        if (!e.target.closest('.nav-links') && !e.target.closest('#categoriesDropdown')) {
            categoriesDropdown.style.display = 'none';
        }
    });

    // Category items in dropdown
    document.querySelectorAll('.category-item').forEach(item => {
        item.addEventListener('click', async () => {
            const category = item.dataset.category;

            // Close dropdown
            categoriesDropdown.style.display = 'none';

            // Update category pills active state
            document.querySelectorAll('.cat-pill').forEach(pill => {
                if (pill.dataset.cat === category) {
                    pill.classList.add('active');
                } else {
                    pill.classList.remove('active');
                }
            });

            // Filter ALL sections by category
            await filterAllSectionsByCategory(category);
        });
    });

    // Category Filter Pills
    document.querySelectorAll('.cat-pill').forEach(btn => {
        btn.addEventListener('click', async () => {
            document.querySelectorAll('.cat-pill').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');

            const cat = btn.dataset.cat;

            // Filter ALL sections by category
            await filterAllSectionsByCategory(cat);
        });
    });

    async function filterAllSectionsByCategory(category) {
        currentCategory = category;

        try {
            // Fetch events for the selected category
            let url = '/api/events';
            let featuredUrl = '/api/events/featured';
            let weekendUrl = '/api/events?weekend=true';

            if (category !== 'all') {
                url += `?category=${encodeURIComponent(category)}`;
                weekendUrl += `&category=${encodeURIComponent(category)}`;
                // For featured, if filtering, just get from the category
                featuredUrl = url;
            }

            // Fetch all data
            const [categoryRes, weekendRes] = await Promise.all([
                fetch(url),
                fetch(weekendUrl)
            ]);

            const categoryEvents = await categoryRes.json();
            const weekendEvents = await weekendRes.json();

            // Update all sections
            if (category === 'all') {
                // Re-fetch featured events
                const featuredRes = await fetch('/api/events/featured');
                const featuredEvents = await featuredRes.json();
                renderHero(featuredEvents);
            } else {
                // Show top events from category as featured
                renderHero(categoryEvents.slice(0, 5));
            }

            renderTrending(categoryEvents.slice(0, 8));
            renderSection(weekendEvents.length > 0 ? weekendEvents.slice(0, 6) : categoryEvents.slice(0, 6), weekendGrid);
            renderSection(categoryEvents.slice(0, 8), discoverGrid);

            // Reinitialize Swiper
            initSwiper();

            // Scroll to top smoothly
            window.scrollTo({ top: 0, behavior: 'smooth' });

        } catch (e) {
            console.error('Error filtering:', e);
        }
    }

    // Global Search
    let searchTimeout;
    globalSearch.addEventListener('input', (e) => {
        clearTimeout(searchTimeout);
        searchTimeout = setTimeout(async () => {
            const query = e.target.value.trim();

            if (query.length === 0) {
                // Reset to current category
                await filterAllSectionsByCategory(currentCategory);
                return;
            }

            // Search
            const res = await fetch(`/api/events?search=${encodeURIComponent(query)}`);
            const results = await res.json();

            renderSection(results.slice(0, 8), discoverGrid);
            renderTrending(results.slice(0, 8));

            // Show search results in weekend too
            renderSection(results.slice(0, 6), weekendGrid);
        }, 300);
    });
});
