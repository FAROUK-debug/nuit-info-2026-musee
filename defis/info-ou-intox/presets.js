// The three demo texts. Written by the team about real (fiction: false) museum exhibits:
// never a real article, never a real person accused of lying.
// `attendu` is the expected tier; check.mjs fails if a preset drifts out of it.

export const PRESETS = {
  fiable: {
    attendu: 'plutôt fiable',
    oeuvre: 'trou-noir-image',
    fr: `La première image d'un trou noir
Publié le 11 avril 2019 · Rédaction : service scientifique du musée

Le 10 avril 2019, la collaboration Event Horizon Telescope (EHT) a présenté la première image d'un trou noir, au cœur de la galaxie M87. Ce trou noir se trouve à environ 55 millions d'années-lumière de la Terre et pèse environ 6,5 milliards de fois la masse du Soleil. Pour l'observer, huit observatoires répartis sur plusieurs continents ont travaillé ensemble, comme un seul télescope de la taille de la Terre. Les résultats sont publiés dans la revue The Astrophysical Journal Letters.

Source : Event Horizon Telescope Collaboration, The Astrophysical Journal Letters, 2019 — https://doi.org/10.3847/2041-8213/ab0ec7`,
    en: `The first image of a black hole
Published on April 11, 2019 · Author: the museum science desk

On April 10, 2019, the Event Horizon Telescope (EHT) collaboration presented the first image of a black hole, at the heart of the galaxy M87. This black hole lies about 55 million light-years from Earth and weighs about 6.5 billion times the mass of the Sun. To observe it, eight observatories spread over several continents worked together, like a single Earth-sized telescope. The results are published in the journal The Astrophysical Journal Letters.

Source: Event Horizon Telescope Collaboration, The Astrophysical Journal Letters, 2019 — https://doi.org/10.3847/2041-8213/ab0ec7`,
  },

  trompeur: {
    attendu: 'douteux',
    oeuvre: 'trou-noir-image',
    fr: `INCROYABLE !!! Le trou noir qu'ils vous cachent

Des experts disent que la première image d'un trou noir, montrée en 2019, prouve à 100 % ce que la science refusait d'admettre. Ce monstre se trouve à 55 millions d'années-lumière de nous… mais en réalité il est à 500 millions d'années-lumière et il se rapproche chaque jour ! Les médias n'en parlent jamais. Tous les astronomes le savent.

Partagez vite avant suppression !!!`,
    en: `INCREDIBLE!!! The black hole they are hiding from you

Experts say the first image of the M87 black hole, shown in 2019, proves 100% what science refused to admit. This monster lies 55 million light-years from us… but in reality it is 500 million light-years away and it gets closer every day! The media never talk about it. Everyone in astronomy knows it.

Share this fast before it gets deleted!!!`,
  },

  difficile: {
    attendu: 'à vérifier',
    oeuvre: 'quartet-tunisien',
    fr: `Comment est né le dialogue national tunisien

En 2013, alors que la Tunisie traversait une crise politique grave, quatre organisations de la société civile — l'UGTT, l'UTICA, la Ligue tunisienne des droits de l'homme et l'Ordre national des avocats — ont réuni les partis autour d'une même table. Ce Quartet a reçu le prix Nobel de la paix le 9 octobre 2015. D'après des archives privées non publiées, les premières rencontres se seraient tenues dans un café de la médina de Tunis, bien avant l'annonce officielle du dialogue.

Source : site officiel du prix Nobel — https://www.nobelprize.org/prizes/peace/2015/summary/`,
    en: `How the Tunisian national dialogue began

In 2013, while Tunisia was going through a serious political crisis, four civil-society organizations — the UGTT, the UTICA, the Tunisian Human Rights League and the National Bar Association — brought the parties around the same table. This Quartet received the Nobel Peace Prize on October 9, 2015. According to unpublished private archives, the first meetings would have been held in a café in the Tunis medina, well before the dialogue was officially announced.

Source: official Nobel Prize website — https://www.nobelprize.org/prizes/peace/2015/summary/`,
  },
};
