# Grocery price comparison: mobile web client (React + Vite)

Interface in English; product names stay as the shops write them (mostly Lithuanian).

Screens: intro, List (add drinks, tick them off, Compare), All prices, product page (photo,
favourite, price in each shop, card discounts), Cards (which loyalty cards you have, what each saves
on your list), Results (savings, best shop, split between shops, totals, item-by-item comparison per
shop), Settings. List, cards and favourites are kept in the browser: no accounts in the MVP.

Shop logos: put barbora.png and rimi.png into public/logos/.

## Run on your Mac
1. Start the backend first (see backend/README.md): `uvicorn api:app --port 8000`
2. Here: `npm install` then `npm run dev`
3. On the Mac open http://localhost:5173

## Open on your iPhone
1. iPhone and Mac on the same Wi-Fi.
2. `npm run dev` prints a "Network" address, e.g. http://192.168.1.15:5173. Open it in Safari.
3. Share → "Add to Home Screen". It opens full screen, like an app.

The client calls /api/...; Vite forwards that to the backend on port 8000,
so the phone does not need to know the backend address.
