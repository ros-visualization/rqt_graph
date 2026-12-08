Tutorial
========

This tutorial draws the graph of `turtlesim <https://docs.ros.org/en/rolling/p/turtlesim/>`_ while a node drives the turtle,
then uses ``rqt_graph`` to find why a new publisher doesn't move the turtle.

.. code-block:: console

   $ sudo apt install ros-rolling-rqt-graph ros-rolling-turtlesim

Open a new terminal for each command that keeps running, and source ROS 2 in each one.

1. Start turtlesim and draw_square
----------------------------------

.. code-block:: console

   $ ros2 run turtlesim turtlesim_node

``draw_square`` makes the turtle draw squares: it subscribes to the pose of the turtle, and publishes velocity commands.

.. code-block:: console

   $ ros2 run turtlesim draw_square

2. Draw the graph
-----------------

.. code-block:: console

   $ ros2 run rqt_graph rqt_graph

The graph is empty: press the refresh button, at the top left.

.. image:: images/nodes_only.png
   :alt: rqt_graph showing turtlesim and draw_square, connected by /turtle1/cmd_vel and /turtle1/pose
   :width: 700

``draw_square`` publishes on ``/turtle1/cmd_vel``, and ``turtlesim`` subscribes to it.
``turtlesim`` publishes on ``/turtle1/pose``, and ``draw_square`` subscribes to it.

3. Show the topics
------------------

In the list next to the refresh button, choose ``Nodes/Topics``.
The topics are boxes now, inside a ``/turtle1`` box: their namespace.

.. image:: images/nodes_topics.png
   :alt: rqt_graph showing the nodes and the topics of turtlesim
   :width: 700

Hover over ``/turtle1/pose``: it turns red, its publisher ``turtlesim`` blue, and its subscriber ``draw_square`` green.

Hover over the arrow from ``/turtlesim`` to ``/turtle1/pose``: its tooltip has the QoS of the publisher.

.. code-block:: text

   Publisher
   node_name: /turtlesim
   topic_name: /turtle1/pose
   QoS settings
   - reliability: reliable
   - durability: volatile
   ...

4. Show everything
------------------

Uncheck all the ``Hide`` options. More topics appear:

* ``/rosout`` and ``/parameter_events``, that all nodes have;
* ``/turtle1/color_sensor``, and the topics of the action ``/turtle1/rotate_absolute``, as one ``/turtle1/rotate_absolute/action_topics`` box: nobody subscribes to them;
* the node of ``rqt_graph`` itself, ``/rqt_gui_py_node_<number>``.
* the node of the ``ros2`` daemon, ``/_ros2cli_daemon_<number>``, if it runs.

Check them again to go back to the simple graph.

In the topic filter, the second text box, type ``/turtle1/pose`` and press ``Enter``: only this topic is drawn.
Type ``/`` and press ``Enter`` to see all the topics again.

5. Find a QoS problem
---------------------

Stop ``draw_square`` with ``Ctrl+C``: the turtle stops.
Publish velocity commands to make it turn, with a ``best_effort`` publisher:

.. code-block:: console

   $ ros2 topic pub -r 10 --qos-reliability best_effort /turtle1/cmd_vel geometry_msgs/msg/Twist "{angular: {z: 1.0}}"

The turtle doesn't turn: it doesn't receive these commands.
Press the refresh button: ``/turtle1/cmd_vel`` is red. Hover over it:

.. image:: images/qos_incompatible.png
   :alt: The topic /turtle1/cmd_vel drawn in red, with a tooltip about a QoS incompatibility
   :width: 700

The publisher of ``ros2 topic pub`` is ``best_effort``, and the subscription of ``turtlesim`` is ``reliable``: they can't talk to each other.
The node of ``ros2 topic pub`` is not drawn: its name starts with ``_``, and ``Debug`` hides it.
``ros2 topic info -v /turtle1/cmd_vel`` shows the QoS of each publisher and subscription too.

Stop ``ros2 topic pub`` with ``Ctrl+C``, and publish again with the default QoS, ``reliable``:

.. code-block:: console

   $ ros2 topic pub -r 10 /turtle1/cmd_vel geometry_msgs/msg/Twist "{angular: {z: 1.0}}"

The turtle turns. Press the refresh button: ``/turtle1/cmd_vel`` is black again.

6. Save the graph
-----------------

Click the last button at the top right, and save the graph as ``rosgraph.png``.
Or click the second one, and save it as ``rosgraph.dot``: it can be drawn again with the first button, or with Graphviz:

.. code-block:: console

   $ dot -Tpng rosgraph.dot -o rosgraph_from_dot.png
