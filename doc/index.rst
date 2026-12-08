rqt_graph
=========

``rqt_graph`` draws the ROS 2 graph: the running nodes, and the topics that connect them.
It is an `rqt <https://docs.ros.org/en/rolling/p/rqt/>`_ plugin: it runs in its own window, or inside ``rqt`` next to other plugins.

.. code-block:: console

   $ sudo apt install ros-rolling-rqt-graph
   $ ros2 run rqt_graph rqt_graph

Press the refresh button, at the top left, to draw the graph:

.. image:: images/nodes_only.png
   :alt: rqt_graph showing turtlesim and draw_square, connected by /turtle1/cmd_vel and /turtle1/pose
   :width: 700

Follow :doc:`tutorials` to look at the graph of turtlesim step by step, and to find a QoS problem.

.. toctree::
   :maxdepth: 2

   self
   tutorials
   Package information </standards>

1. Running it
-------------

* ``ros2 run rqt_graph rqt_graph`` opens ``rqt_graph`` in its own window.
* ``rqt -s rqt_graph`` does the same, from ``rqt``.
* ``rqt`` opens ``rqt``: add ``rqt_graph`` from ``Plugins > Introspection > Node Graph``.

The graph is not updated on its own: press the refresh button to draw the nodes and topics that run now.
See :ref:`Known issues`: today the graph is empty at startup, until the refresh button is pressed.

2. Choosing the graph
---------------------

The list next to the refresh button chooses what is drawn:

* ``Nodes only``: the nodes are ellipses, and an arrow goes from each publisher to each subscriber, with the name of the topic.
* ``Nodes/Topics (active)``: the topics are boxes too, between their publishers and their subscribers.
* ``Nodes/Topics (all)``: today the same as ``Nodes/Topics (active)`` (see :ref:`Known issues`).

.. image:: images/nodes_topics.png
   :alt: rqt_graph showing the nodes and the topics of turtlesim
   :width: 700

``rqt_graph`` reads the graph from the ROS 2 discovery, like ``ros2 node list`` and ``ros2 topic list``: the nodes don't need to do anything.
A node is drawn only if it has a publisher or a subscription, which all nodes have, on ``/rosout`` and ``/parameter_events``.

3. Filtering
------------

The two text boxes after the list filter the nodes and the topics.
Each one is a comma separated list of names and regular expressions:

* a name keeps the node, or the topic, with exactly this name: ``/turtlesim``;
* a regular expression keeps the ones whose name starts with a match: ``/robot1/.*`` keeps the nodes in the namespace ``/robot1``;
* a ``-`` before a name or a regular expression removes the ones that match: ``-/turtle1/pose``;
* ``/``, or an empty box, keeps all of them.

A text with only letters, digits, ``_`` and ``/`` is a name, compared as a whole: ``/robot1`` only keeps a node named ``/robot1``, not the nodes in its namespace.
Any other text is a regular expression.

The filter is applied when ``Enter`` is pressed, or when the text box loses the focus.
The text boxes complete the names of the nodes and of the topics.

4. Grouping and hiding
----------------------

The ``Group`` options draw several topics as one box:

* ``Namespaces``: a box around the nodes and the topics of the same namespace, up to this depth. 0 draws no boxes.
* ``Actions``: the topics of each action, as one ``<action>/action_topics`` box.
  It only finds the topics of ROS 1 actions: see :ref:`Known issues`.
* ``tf``: ``/tf`` and ``/tf_static`` as one ``/tf`` box.
* ``Images``: the topics of each image, as one ``<image>/image_topics`` box.
  The image needs ``<image>/compressed``, and at least two more of ``<image>``, ``<image>/compressedDepth`` and ``<image>/theora``.

.. image:: images/groups.png
   :alt: rqt_graph with namespaces boxes, and the tf and image topics grouped
   :width: 700

The ``Hide`` options remove parts of the graph:

.. image:: images/hide_options.svg
   :alt: A dead sink is a topic without subscribers. A leaf topic has only one connection.

* ``Dead sinks``: the topics without subscribers.
* ``Leaf topics``: the topics with only one connection: one publisher, or one subscriber.
* ``Debug``: the nodes and the topics whose name contains ``/rqt``, ``/rosout``, ``/rviz``, ``/clock``, ``/monitor``...
  (the full list is ``QUIET_NAMES`` in ``dotcode.py``),
  and the ones whose last part starts with ``_``, like the node ``/_ros2cli_1234`` of ``ros2 topic pub``.
* ``tf``: ``/tf`` and ``/tf_static``.
* ``Unreachable``: does nothing in ROS 2 (see :ref:`Known issues`).
* ``Params``: ``/parameter_events``.

5. Reading the graph
--------------------

* Hover over a node or a topic: it is drawn in red, the arrows that come into it in blue, and the arrows that go out of it in green.
  ``Highlight`` turns this off.
* Hover over an arrow between a node and a topic: its tooltip has the QoS of the publisher, or of the subscription.
* A topic drawn in red has a problem: some of its publishers and subscriptions can't talk to each other.
  Hover over it to see which ones:

  * their QoS are incompatible, like a ``best_effort`` publisher and a ``reliable`` subscription;
  * their message types are different.

.. image:: images/qos_incompatible.png
   :alt: The topic /turtle1/cmd_vel drawn in red, with a tooltip about a QoS incompatibility
   :width: 700

Zoom with the mouse wheel, and move the graph by dragging it.
``Fit`` fits the graph in the window when it is redrawn, and the button next to it fits it now.

6. Saving and loading
---------------------

The four buttons at the top right:

* load a graph from a DOT file,
* save the graph as a DOT file,
* save it as an SVG image,
* save it as a PNG, JPG, BMP or TIFF image.

A loaded graph is drawn as it is: the list, the filters and the options are disabled, until the refresh button is pressed.
The DOT file can also be drawn with `Graphviz <https://graphviz.org/>`_: ``dot -Tpng rosgraph.dot -o rosgraph.png``.

When ``rqt_graph`` closes, it saves the choice of the list, the filters and the options, and restores them the next time.

.. _Known issues:

7. Known issues
---------------

* At startup, ``rqt_graph`` reads the graph before the nodes are discovered: the graph is empty until the refresh button is pressed.
* ``Nodes/Topics (active)`` and ``Nodes/Topics (all)`` draw the same graph.
* ``Actions`` looks for the five topics of ROS 1 actions (``goal``, ``cancel``, ``status``, ``result`` and ``feedback``).
  ROS 2 actions have two topics, ``<action>/_action/feedback`` and ``<action>/_action/status``, and services: they are not grouped.
* ``Unreachable`` has no effect: ``rqt_graph`` never marks a node as unreachable in ROS 2. A stopped node is removed at the next refresh.
* With a node filter, the grouped ``tf`` and image boxes still have the arrows of the nodes that were filtered out:
  those nodes are drawn with their internal names, like ``n__camera``.
* The tooltip of a node only has its name, and the tooltip of a topic is ``topic:<name>``.
