# Guide pour l'équipe opérations

L'application montre chaque matin qui a payé, qui doit de l'argent et ce qu'il faut faire. Il n'y a rien à installer : il suffit d'ouvrir le lien, sur ordinateur ou sur téléphone. La langue se choisit en haut de l'écran : **Français** ou **English**.

## La routine du matin

### 1. Ouvrez le lien

Les résultats s'affichent tout de suite. Les pages se choisissent en haut de l'écran.

### 2. Importer

1. Exportez les transactions depuis Wave Business (fichier CSV).
2. Exportez la discussion du groupe WhatsApp, sans les médias (fichier TXT).
3. Ajoutez les deux fichiers, puis cliquez sur **Recalculer**.

Si un fichier n'est pas bon, l'application le refuse et rien ne change. Le bouton **Revenir aux données de démonstration** annule l'import.

### 3. Aujourd'hui

Lisez dans cet ordre :

- le total des impayés et le nombre de chauffeurs en retard ;
- les encaissements d'hier et du dernier jour ouvré ;
- les **actions du jour** : « Urgent » d'abord, « À suivre » ensuite.

### 4. À vérifier

**Paiement non identifié.** Cherchez qui a payé, choisissez le chauffeur, écrivez comment vous le savez, puis cliquez sur **Attribuer ce paiement**. Le solde est recalculé. Si vous ne savez pas, n'attribuez pas : un paiement non identifié vaut mieux qu'un paiement donné au mauvais chauffeur.

**Alertes.** Ouvrez l'alerte, lisez la preuve, faites le nécessaire, écrivez ce que vous avez fait, puis cliquez sur **Marquer comme traité**.

### 5. Relances

Les messages sont prêts. Copiez le texte et collez-le dans WhatsApp. **Rien n'est envoyé automatiquement.**

Si vous voyez « À vérifier avant envoi », réglez d'abord le point contesté.

### 6. Télécharger Excel

Le bouton est en bas de chaque page. Le fichier contient les soldes, le résumé, les alertes et les relances.

## Comprendre un solde

| Solde | Signification |
| --- | --- |
| Positif | Le chauffeur doit cet argent |
| Zéro | Il est à jour |
| Négatif | Il a payé en avance |

Solde = solde au 31 janvier + versements dus − paiements reçus. La page **Chauffeurs** montre le calcul jour par jour.

## Bien écrire les paiements en espèces

Dans le groupe WhatsApp, la Caisse Bureau écrit **un message par paiement**, avec le nom et le montant en chiffres :

> Bamba 11 000

Pour corriger, le même jour :

> Correction : Bamba 20 000, pas 22 000

Un message sans nom ou sans montant n'est pas compté. Il apparaît dans les alertes.

## À savoir

- Sur la version en ligne, les imports, les attributions et les alertes traitées **sont effacés quand l'application redémarre**. Téléchargez l'Excel pour garder une trace.
- Les imports sont visibles par toutes les personnes qui ont le lien.
- L'application est réglée pour la période du 1 au 21 février 2027. Pour une autre période, il faut modifier les dates dans `config.yaml`.
- Un véhicule à l'arrêt n'annule un versement que si la raison est notée et vérifiée. Voir avec le superviseur.
