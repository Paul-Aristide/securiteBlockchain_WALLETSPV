Universit� F�lix Houphou�t-Boigny  �  UFR MI  �  Master 1 RIST
Blockchain et Technologies Distribu�es  �  Ann�e 2025-2026	


Projet de recherche Version courte
Mod�lisation et simulation d'une attsaaque par �clipse sur r�seau contraint (3G/4G)
Question de recherche
Comment les caract�ristiques des r�seaux mobiles augmentent-elles la faisabilit� d'une �clipse sur wallet SPV ?
D�marche
    - Simulation NS-3 / OMNeT++ avec couche 3G/4G
    - Monopolisation des connexions entrantes
    - Taux de succ�s selon mobilit� / qualit� signal
Livrable scientifique
Mod�le analytique + m�triques


Projet de recherche Version Longue
R�sum� ex�cutif
Ce projet de fin de module propose d'explorer la vuln�rabilit� des wallets SPV (Simple Payment Verification) aux attaques par �clipse, en int�grant les contraintes sp�cifiques des r�seaux mobiles 3G/4G. L'originalit� de l'approche r�side dans le couplage entre la simulation r�seau (couche physique et liaison) et la mod�lisation analytique des m�canismes de consensus blockchain. Les r�sultats attendus permettront de quantifier le surrisque li� � l'usage de terminaux mobiles dans l'�cosyst�me blockchain.
1. Contexte scientifique et positionnement
1.1 L'attaque par �clipse : un risque pour les n?uds l�gers
Une attaque par �clipse (eclipse attack) consiste pour un attaquant �monopoliser l'ensemble des connexions entrantes et sortantes�d'un n?ud victime, l'isolant ainsi du reste du r�seau P2P�. La victime n'a alors plus qu'une vision partielle et potentiellement falsifi�e de la blockchain, ce qui peut permettre des doubles d�penses ou d'autres formes de fraudes�.
Dans le contexte des wallets SPV (notamment sur mobile), ce risque est particuli�rement critique car :
    - Ressources limit�es�: le wallet ne t�l�charge que les en-t�tes de blocs et utilise des filtres de Bloom pour interroger les pairs�
    - Faible redondance�: moins de connexions actives qu'un n?ud complet, r�duisant la diversit� des sources d'information
    - D�pendance aux pairs�: absence de validation compl�te de la cha�ne, n�cessitant une confiance accrue dans les pairs connect�s�

1.2 Sp�cificit�s des r�seaux mobiles
Les r�seaux 3G/4G introduisent des contraintes qui peuvent�faciliter l'attaque par �clipse�:
Contrainte	Impact sur la vuln�rabilit�
Mobilit�	Changements fr�quents d'adresse IP et de point d'attache, rendant difficile la constitution d'un ensemble stable de pairs de confiance
Qualit� du signal	Fluctuations induisant des reconnexions, p�riodes de vuln�rabilit� accrue lors du bootstrap
Latence et d�bit	D�lais suppl�mentaires pouvant masquer des manipulations par l'attaquant
NAT et restrictions op�rateur	Connectivit� asym�trique, complexifiant l'�tablissement de connexions entrantes directes

2. Question de recherche et objectifs
Question de recherche principale :
Comment les caract�ristiques des r�seaux mobiles 3G/4G augmentent-elles la faisabilit� d'une attaque par �clipse sur un wallet SPV ?
Questions subsidiaires :
    1. Quel est l'impact de la mobilit� sur la probabilit� qu'un attaquant monopolise les slots de connexion d'un wallet SPV ? (Ne pas faire)
    2. Dans quelle mesure la d�gradation du signal et les reconnexions successives cr�ent-elles des fen�tres d'opportunit� pour l'attaquant ?
    3. Quelles m�triques permettent de d�tecter une tentative d'�clipse dans un contexte mobile contraint ?
3.1 Architecture de simulation
Le projet s'appuiera sur une�architecture de simulation coupl�e. Cette architecture � deux couches simule l'interaction entre un r�seau blockchain P2P et un r�seau mobile contraint (3G/4G) pour �tudier les attaques par �clipse sur les wallets SPV�:
Couche sup�rieure : Simulation Blockchain
Elle mod�lise l'�cosyst�me blockchain avec trois types d'entit�s interconnect�es via un r�seau P2P :
    - Wallet SPV (victime)�: Repr�sente un utilisateur mobile ex�cutant un wallet l�ger qui ne t�l�charge que les en-t�tes de blocs. Il �tablit des connexions avec des pairs honn�tes ou malveillants.
    - N?uds honn�tes�: N?uds complets du r�seau qui fournissent des donn�es blockchain l�gitimes. Ils forment le r�seau de r�f�rence que la victime devrait normalement contacter.
    - Attaquant (multiples n?uds contr�l�s)�: Ensemble de n?uds malveillants sous le contr�le de l'attaquant, cherchant � monopoliser toutes les connexions entrantes de la victime.
    - Couche P2P Blockchain�: G�re les m�canismes d'�change (connexions entrantes/sortantes, annonces de blocs, requ�tes de donn�es) et simule le protocole de d�couverte de pairs.
Couche inf�rieure : Simulation R�seau Mobile
Elle introduit les contraintes physiques des r�seaux cellulaires qui affectent la connectivit� :
    - Mod�le de mobilit� (Random Waypoint)�: D�finit les d�placements du terminal mobile (vitesse, trajectoire, pauses) influen�ant les changements d'adresse IP et les handovers.
    - Mod�le de signal 3G/4G (SINR, blocage)�: Simule la qualit� de la liaison radio (rapport signal/bruit) en fonction de la position g�ographique et des obstacles, d�terminant les d�bits et les taux d'erreur.
    - Mod�le de d�gradation/reconnexion�: Traduit la d�t�rioration du signal en �v�nements r�seau (pertes de connexion, d�lais de reconnexion, re-bootstrap des pairs).
Lien entre les deux couches
La couche mobile alimente dynamiquement la couche blockchain en �v�nements de connectivit� (handovers, reconnexions, pertes de paquets). Ces perturbations cr�ent des�fen�tres de vuln�rabilit�pendant lesquelles l'attaquant peut plus facilement usurper l'identit� des pairs honn�tes et s'ins�rer dans le voisinage de la victime, rendant l'�clipse plus probable que sur un r�seau filaire stable.


3.2 Choix des outils de simulation
Option recommand�e : NS-3�
    - Modules existants pour les protocoles WiFi, LTE (Lena), et la simulation de r�seaux P2P
    - Possibilit� d'impl�menter des n?uds de blockchain personnalis�s via C++
    - Interface d'animation pour visualiser les flux d'attaque
    - Large biblioth�que de mod�les de mobilit�
Approche alternative : OMNeT++ avec INET Framework
    - Permet une modularit� plus pouss�e�
    - Couche r�seau 4G via le module SimuLTE
    - Int�gration possible avec des mod�les de r�seaux opportunistes�
3.3 Mod�lisation de l'attaque
L'attaque par �clipse sera mod�lis�e selon le cadre formel suivant��:
Hypoth�ses de base :
    - Un attaquant contr�le�r�n?uds malveillants
    - Le wallet SPV victime dispose de�K�slots de connexion (typiquement 8)
    - L'attaquant tente de remplir l'int�gralit� des�K�slots
Param�tres variables simul�s :
    - Mobilit�: vitesse de d�placement, mod�le de trajectoire, fr�quence des handovers
    - Qualit� signal�: SINR, taux d'erreur binaire, probabilit� de perte de connexion
    - Strat�gie d'attaque�: timing des requ�tes de connexion, persistance
Sc�narios comparatifs :
    1. R�seau filaire (r�f�rence - sans contrainte mobile)
    2. R�seau 4G avec mobilit� mod�r�e (pi�ton, <5 km/h)
    3. R�seau 4G avec mobilit� �lev�e (v�hicule, >30 km/h)
    4. R�seau 4G avec d�gradation de signal (zone rurale, brouillage)

4. Mod�lisation analytique
4.1 Mod�le Markovien des �tats du n?ud mobile
L'�tat du n?ud SPV mobile peut �tre mod�lis� comme un processus de Markov semi-Markovien�:
�tats :
  S? : Connect� - r�seau stable, ensemble de pairs complet
  S? : En mobilit� - handover en cours, connectivit� instable
  S? : Attente de reconnexion - perte de signal
  S? : Bootstrap - r�initialisation des connexions P2P
  S? : �clips� - toutes les connexions contr�l�es par l'attaquant
4.2 Probabilit� de succ�s de l'�clipse
La probabilit� que l'attaquant r�ussisse � �clipser le n?ud victime peut s'exprimer comme :
P(�clipse) = P(atteindre K slots) � P(maintenir K slots pendant ?t)
O� :
    - P(atteindre K slots)�: probabilit� que l'attaquant occupe tous les slots disponibles
    - ?t�: dur�e critique n�cessaire pour mener une attaque (double d�pense)�
Ces probabilit�s d�pendent de mani�re non-lin�aire des param�tres du r�seau mobile.
4.3 M�triques propos�es
M�trique	D�finition	Objectif
Taux d'occupation adverse	Proportion des connexions entrantes contr�l�es par l'attaquant	�valuer la gravit� de l'isolement
Fen�tre de vuln�rabilit�	Dur�e pendant laquelle le n?ud est en �tat S? ou S? (reconnexion/bootstrap)	Quantifier les opportunit�s d'attaque
Temps de reconstitution	D�lai n�cessaire pour restaurer un ensemble de pairs diversifi�	Mesurer la r�silience
D�lai de propagation	�cart entre le temps de r�ception d'un bloc et le temps attendu	D�tecter une anomalie comportementale
D�tection par changement de distribution	Test statistique d�tectant une modification de la topologie du voisinage�	D�tection en temps r�el

5. Livrables scientifiques attendus
5.1 Mod�le analytique formalis� (Ne pas faire)
    - Description math�matique du processus de Markov avec ses propri�t�s de convergence
    - Expression des probabilit�s de transition en fonction des param�tres r�seau (mobilit�, signal)
    - D�monstration des conditions de vuln�rabilit� critique
5.2 Plateforme de simulation op�rationnelle
    - Code NS-3/OMNeT++ document� et reproductible
    - Scripts d'automatisation des sc�narios de test
    - Modules de capture et d'analyse des m�triques
5.3 R�sultats exp�rimentaux
    - Courbes de taux de succ�s de l'attaque en fonction de la mobilit� et de la qualit� du signal
    - Analyse comparative des diff�rents sc�narios r�seau
    - Identification des seuils critiques (vitesse, SINR minimal)
5.4 Recommandations pour les wallets mobiles
    - Strat�gies de s�lection de pairs robustes � la mobilit�
    - M�canismes de d�tection pr�coce d'�clipse
    - Suggestions pour les protocoles P2P blockchain adapt�s aux contraintes mobiles

Ce projet constitue un pont entre les probl�matiques de s�curit� blockchain et les contraintes des r�seaux mobiles, deux domaines en pleine convergence avec l'essor des applications d�centralis�es sur terminaux mobiles.

Deadline 08 Aout 2026