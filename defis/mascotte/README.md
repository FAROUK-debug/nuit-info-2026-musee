# Faire revenir une mascotte d'antan (CESI Arras)

Équipe : C (Ali, Chaima, Bochra) · branche `defi/mascotte`

Une mascotte d'interface **originale** (pas de Clippy, Navi ni autre personnage sous droits) intégrée au musée, qui connaît le contexte, aide pour de vrai et sait se taire. L'IA est facultative : une mécanique contextuelle côté interface suffit.

## Les 5 exigences du socle

1. **Intégration cohérente et originale** : visuel, ton et micro-interactions propres à l'équipe, liés au musée 2006 → 2046.
2. **Réactivité au contexte, 3 situations minimum** : par ex. arrivée dans une salle, erreur ou blocage, réussite d'une action, inactivité prolongée.
3. **Aide réellement utile** : au moins une intervention avec un gain concret (raccourci clavier, explication ciblée, prévention d'erreur, guidage).
4. **Contrôle laissé à l'utilisateur** : réduire, faire taire, régler la fréquence (curseur « discrète ↔ bavarde »), choix mémorisé dans `localStorage`. Bonus : un « mode Clippy » insistant activable pour comparer.
5. **Accessibilité** : utilisable au clavier, compréhensible sans le son, `prefers-reduced-motion` respecté.

## Intégration

La mascotte vit sur **tout le musée** (pas seulement derrière une porte) : le code reste dans `defis/mascotte/`, et le musée l'importe avec une seule ligne. Cette ligne touche la racine : prévenir Farouk avant de l'ajouter.

Lot : carte cadeau de 150 € pour l'équipe lauréate. Voir le README racine pour les règles.
